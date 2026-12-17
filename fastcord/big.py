"""FastCord native settings. Apply after the base and updater overlays."""
from pathlib import Path
import json
ui = Path("crates/yapfast-iced/src")
core = Path("crates/yapfast-core/src")
def edit(file, old, new):
    p = ui/file if isinstance(file,str) else file
    data = p.read_text()
    assert data.count(old)==1,(file,old)
    p.write_text(data.replace(old,new))

edit("plugin_safe.rs","&& !app.crash_later","""&& !app.crash_later
        && app.win.settings.get().is_some_and(|s| s.section == Some(crate::settings::Section::Plugins))""")
edit("app/view.rs","crate::plugin_safe::view(self.crash_later,", "crate::plugin_safe::view(!crate::plugin_safe::asking(self),")
edit("tests/plugins_safe.rs",'    open_plugins(&mut app);\n    assert!(shows(&app, TITLE), "asked, in a dialog");','''    assert!(!crate::plugin_safe::asking(&app));
    assert!(!present(&app, TITLE));
    assert!(app.client.state().plugin_crash.is_some());
    open_plugins(&mut app);
    assert!(shows(&app, TITLE), "asked, in a dialog");''')
edit("layout.rs","pub struct Prefs {","""pub struct Prefs {
    pub keep_live_preview: bool,
    pub direct_voice_switch: bool,""")
edit(core/"application.rs","pub struct Application {","pub struct Application {\n    pub direct_voice_switch: bool,")
edit("app/mod.rs","layout.remember(&mut client.app);","""layout.remember(&mut client.app);
        client.app.direct_voice_switch = layout.prefs.direct_voice_switch;""")
edit(core/"application/calls.rs","self.state.switch_voice = Some(id);","""self.state.switch_voice = Some(id);
                if self.direct_voice_switch && self.state.pending_camera.is_none()
                    && self.state.pending_watch.is_none() {
                    return self.confirm_voice_switch();
                }""")
stage="call/stage/mod.rs"
edit(stage,"!(app.shell.focused || window)", "!(app.shell.focused || window || app.layout.prefs.keep_live_preview)")
edit(stage,"let watching: Vec<&str> = voice","""if app.layout.prefs.keep_live_preview && voice.sharing.is_some()
        && !popped(app).contains(&Focus::OwnScreen) {
        return Pip::Shared;
    }
    let watching: Vec<&str> = voice""")
for f in [stage,"call/corner.rs"]:
    edit(f,"live && !app.shell.focused {","live && !app.shell.focused && !app.layout.prefs.keep_live_preview {")
edit("call/corner.rs","share_status(voice).to_owned(),",'format!("{} · {} {} FPS", share_status(voice), tr("Target"), voice.quality.fps),')
pages="settings/pages/mod.rs"
edit(pages,"    EnhancedLivePreview(bool),","""    KeepLivePreview(bool),
    DirectVoiceSwitch(bool),
    QuickMode(u8),
    EnhancedLivePreview(bool),""")
edit(pages,"            Pref::EnhancedLivePreview(on) => {",'''            Pref::KeepLivePreview(on) => {
                prefs.keep_live_preview = on;
                cx.keep("keep_live_preview", on);
            }
            Pref::DirectVoiceSwitch(on) => {
                prefs.direct_voice_switch = on;
                cx.client.app.direct_voice_switch = on;
                cx.keep("direct_voice_switch", on);
            }
            Pref::QuickMode(mode) => {
                self.pref(Pref::KeepLivePreview(mode == 1), cx);
                self.pref(Pref::EnhancedLivePreview(mode == 1), cx);
                self.pref(Pref::CompactDisplay(mode == 2), cx);
            }
            Pref::EnhancedLivePreview(on) => {''')
cat="settings/catalog.rs"
edit(cat,"    LivePreview in Video:",'''    KeepLivePreview in Video: later("Keep preview live in background"),
        later("Prioritize your stream in the corner when leaving the call view."), "", "pip vista previa directo";
    DirectVoiceSwitch in Input: later("Switch calls without confirmation"),
        later("Joining another voice channel will disconnect the current call."), "", "voz cambio rapido canal";
    QuickMode in Video: later("Quick profiles"),
        later("Streaming keeps a detailed preview. Minimal uses compact chat. Call resets both."), "", "perfiles rapido minimal";
    LivePreview in Video:''')
edit(cat,"        Key::LivePreview =>",'''        Key::KeepLivePreview => back_off(prefs.keep_live_preview, Pref::KeepLivePreview),
        Key::DirectVoiceSwitch => back_off(prefs.direct_voice_switch, Pref::DirectVoiceSwitch),
        Key::LivePreview =>''')
v="settings/voice.rs"
edit(v,"        let unmute = self.cx.layout.unmute_on_join.unwrap_or(true);","""        card = card.push(self.flip(Key::DirectVoiceSwitch, self.cx.layout.prefs.direct_voice_switch, Pref::DirectVoiceSwitch));
        let unmute = self.cx.layout.unmute_on_join.unwrap_or(true);""")
edit(v,"        self.card(Card::Video)",'''        self.card(Card::Video)
            .push(self.row(Key::QuickMode).below(form::buttons([
                action(theme, tr("Call"), Kind::Plain, Some(pref_message(Pref::QuickMode(0)))).small().into(),
                action(theme, tr("Streaming"), Kind::Plain, Some(pref_message(Pref::QuickMode(1)))).small().into(),
                action(theme, tr("Minimal"), Kind::Plain, Some(pref_message(Pref::QuickMode(2)))).small().into(),
            ])).view(look))
            .push(self.flip(Key::KeepLivePreview, self.cx.layout.prefs.keep_live_preview, Pref::KeepLivePreview))''')
translations={
"Keep preview live in background":"Mantener la vista previa en segundo plano",
"Prioritize your stream in the corner when leaving the call view.":"Da prioridad a tu transmisión en la esquina al salir de la vista de llamada.",
"Switch calls without confirmation":"Cambiar de llamada sin confirmación",
"Joining another voice channel will disconnect the current call.":"Al entrar en otro canal de voz se desconectará la llamada actual.",
"Quick profiles":"Perfiles rápidos",
"Streaming keeps a detailed preview. Minimal uses compact chat. Call resets both.":"Directo mantiene la vista previa mejorada. Minimal compacta el chat. Llamada restablece ambos.",
"Target":"Objetivo","Call":"Llamada","Streaming":"Directo","Minimal":"Minimal"}
for code in ["es-ES","es-419"]:
    p=Path("assets/translations")/code/"LC_MESSAGES/yapfast-ui.po"
    data=p.read_text()
    for en,es in translations.items():
        key='msgid '+json.dumps(en)
        if key not in data:
            data+='\n'+key+'\nmsgstr '+json.dumps(es,ensure_ascii=False)+'\n'
    p.write_text(data)

# Screen IDs are backend-specific. Require every attached display to qualify.
edit(ui.parent/"Cargo.toml",'["Win32_Globalization"]','["Win32_Globalization", "Win32_Graphics_Gdi"]')
s="call/popups/share.rs"
edit(s,"pub struct Share {","pub struct Share {\n    pub high_refresh: bool,")
edit(s,"    let share = Share {","""    let mut share = Share {
        high_refresh: app.layout.voice.gpu_encoding.unwrap_or(true) && high_refresh_desktop(),""")
edit(s,"        let mut share = Share {","        let mut share = Share {\n            high_refresh: false,")
edit(s,"impl Share {",'''#[cfg(not(windows))]
fn high_refresh_desktop() -> bool { false }

#[cfg(windows)]
fn high_refresh_desktop() -> bool {
    use windows_sys::Win32::Graphics::Gdi::{
        EnumDisplayDevicesW, EnumDisplaySettingsW, DISPLAY_DEVICEW,
        DEVMODEW, DISPLAY_DEVICE_ATTACHED_TO_DESKTOP, ENUM_CURRENT_SETTINGS,
    };
    let mut found = false;
    for index in 0..64 {
        let mut device = DISPLAY_DEVICEW::default();
        device.cb = std::mem::size_of::<DISPLAY_DEVICEW>() as u32;
        // SAFETY: null selects adapters, and the sized output buffer lives through the call.
        if unsafe { EnumDisplayDevicesW(std::ptr::null(), index, &mut device, 0) } == 0 {
            return found;
        }
        if device.StateFlags & DISPLAY_DEVICE_ATTACHED_TO_DESKTOP == 0 { continue; }
        let mut mode = DEVMODEW::default();
        mode.dmSize = std::mem::size_of::<DEVMODEW>() as u16;
        // SAFETY: Windows supplied the terminated device name. No extra driver data is requested.
        if unsafe { EnumDisplaySettingsW(device.DeviceName.as_ptr(), ENUM_CURRENT_SETTINGS, &mut mode) } == 0
            || mode.dmDisplayFrequency < 120 {
            return false;
        }
        found = true;
    }
    false
}

impl Share {
    fn fastcord_120(&self) -> bool {
        self.high_refresh && matches!(self.pick.and_then(|i| self.sources.get(i)), Some(Source::Display(_)))
    }

    fn limit_rate(&mut self) {
        if self.quality.fps > 60 && !self.fastcord_120() { self.quality.fps = 60; }
    }
''')
edit(s,"    app.call.share = Some(share);","    share.limit_rate();\n    app.call.share = Some(share);")
edit(s,"share.pick = Some(pick);","share.pick = Some(pick);\n                share.limit_rate();")
edit(s,"share.quality.fps = fps;","share.quality.fps = fps;\n                share.limit_rate();")
edit(s,"for fps in StreamQuality::FRAME_RATES {","for fps in StreamQuality::FRAME_RATES.into_iter().chain(share.fastcord_120().then_some(120)) {")
edit(s,"let Some(share) = app.call.share.take() else {","let Some(mut share) = app.call.share.take() else {")
edit(s,"            let picked = share.pick.and_then",'''            if share.quality.fps > 60 {
                share.high_refresh = app.layout.voice.gpu_encoding.unwrap_or(true) && high_refresh_desktop();
                share.limit_rate();
            }
            if share.switching && share.pick.is_some() && app.client.state().voice.quality.fps > 60
                && (!share.fastcord_120() || !high_refresh_desktop()) {
                app.client.dispatch(Action::Voice(Command::StreamFps(60)));
            }
            let picked = share.pick.and_then''')
