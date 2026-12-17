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

# Reuse the native stream tile with its viewer controls for every remote share.
grid="call/stage/layout.rs"
def span(file,start,end,value=""):
    data=(ui/file).read_text()
    i=data.index(start)
    edit(file,data[i:data.index(end,i)],value)
span(grid,"    /// Those whose streams","    pub fn streams","    /// Each remote stream has a tile independent of its camera.\n")
edit(grid,"person.streaming && person.video.is_some() && !person.local","person.streaming && !person.local")
span(grid,"    /// Whether someone's stream shows","    fn index")
edit(grid,"!self.hide_non_video || self.stream_in_tile(person)","!self.hide_non_video")
span(grid,"            Slot::Person(person) => {\n                let person = &self.participants[person];\n                if self.stream_in_tile","        }\n    }\n\n    /// The tiles the stage",'''            Slot::Person(person) => Focus::Person(self.participants[person].id.clone()),
''')
span(grid,"            (Slot::Person(person), Focus::Stream(id))","            _ => false,")
span(grid,"                } else if self.stream_in_tile(person)","                } else {")
span(stage,"/// How wide the Watch stream pill","/// The controls' row")
span(stage,"            // Someone who shares without a camera","            let filmed = camera_shown")
span(stage,"            } else if let Some(watching) = watching {","            } else {\n                // Their picture")
span(stage,"            if streams_here && !watched {","            let mut marks")
edit(stage,"            let marks_count = marks.len();\n","")
edit(stage,"person.streaming && (person.local || person.video.is_none())","person.streaming && person.local")
edit(stage,"            let full_stream = full && streams_here;\n","")
edit(stage,".ring(ring.filter(|_| !full_stream))",".ring(ring)")
edit(stage,"ring.filter(|_| full_stream),","None,")
span(stage,"            if streams_here && !watched && size.height","            tile\n        }\n    };")
for old,new in [
("a_stream_takes_its_own_tile_only_beside_a_camera","remote_streams_take_their_own_tiles_with_or_without_cameras"),
("stage.streams().collect::<Vec<_>>(), [2]","stage.streams().collect::<Vec<_>>(), [1, 2]"),
("                Slot::Stream(2),","                Slot::Stream(1),\n                Slot::Stream(2),"),
('Focus::Stream("bo".into())), Some(1)','Focus::Stream("bo".into())), Some(2)'),
('Some(3),\n            "in her tile"','Some(1),\n            "in the stream tile"'),
('Focus::Person("cy".into())), Some(5)','Focus::Person("cy".into())), Some(6)'),
("for slot in 0..6 {","for slot in 0..7 {"),("stage.focus_at(6), None","stage.focus_at(7), None"),
("[Slot::OwnScreen, Slot::Person(1), Slot::Person(3)]","[Slot::OwnScreen, Slot::Stream(1), Slot::Person(3)]"),
("stage.pip_slot(Pip::Watched(1)), Some(1)","stage.pip_slot(Pip::Watched(1)), Some(0)"),
("[Slot::Person(0), Slot::Person(1), Slot::Person(2)]","[Slot::Stream(1), Slot::Person(0), Slot::Person(1), Slot::Person(2)]"),
("for slot in 0..3 {","for slot in 0..4 {"),
("Ana's stream shows in her tile; popped out, her tile shows her.","Popping out Ana's stream leaves her avatar in place."),
('stage.tile_of(Slot::Person(1)), Focus::Stream','stage.tile_of(Slot::Stream(1)), Focus::Stream')]:
    edit(grid,old,new)

# Use the same live server snapshot, hierarchy and backend command as the member menu.
members=core/"application/members.rs"
edit(members,"    pub fn role_choices(&self, place:",'''    pub fn profile_role_choices(&self, user: &str) -> Vec<RoleChoice> {
        #[cfg(feature = "discord")]
        if self.state.discord_online && self.state.server_settings.is_none()
            && let Some(place) = self.member_place(user)
            && self.may_in_server(place, Permission::ManageRoles)
            && let Some((server, _, _)) = self.discord_place(place)
        {
            // Avoid treating an unknown membership as an empty list of roles.
            let known = self.discord.as_ref()
                .and_then(|d| d.names.read().shared_roles(&server.id, user)).is_some();
            if known || self.state.members.iter().flatten()
                .flat_map(|group| group.iter()).any(|member| member.id == user) {
                return self.role_choices(place, user);
            }
        }
        let _ = user;
        Vec::new()
    }

    pub fn role_choices(&self, place:''')
pm="profile/mod.rs"
edit(pm,"pub enum Event {",'''pub enum Event {
    RolePicker(String),
    SetServerRole { place: String, user: String, role: String, add: bool },''')
edit(pm,"pub struct Profiles {","pub struct Profiles {\n    role_picker: Option<String>,")
edit(pm,"self.card = Some(Card { user, at });","self.role_picker = None;\n        self.card = Some(Card { user, at });")
edit(pm,"            Event::Befriend(user) =>",'''            Event::RolePicker(user) => {
                self.role_picker = (self.role_picker.as_ref() != Some(&user)).then_some(user);
            }
            Event::SetServerRole { place, user, role, add } => {
                if cx.state().selected.as_ref() == Some(&place)
                    && cx.state().profile.as_ref().is_some_and(|p| p.profile.id == user)
                    && cx.client.app.profile_role_choices(&user).iter()
                        .any(|c| c.role.id == role && c.grantable && c.held != add) {
                    self.role_picker = None;
                    cx.dispatch(Action::ChangeMember {
                        place, user, change: yapfast_core::chat::MemberChange::Role { role, add },
                    });
                }
            }
            Event::Befriend(user) =>''')
body="profile/body.rs"
edit(body,"    if !profile.roles.is_empty() {",'''    let roles = if matches!(mode, Mode::Card | Mode::Side) && !look.view.loading && !look.view.kept {
        ctx.app.profile_role_choices(&profile.id)
    } else { Vec::new() };
    if !profile.roles.is_empty() || roles.iter().any(|r| r.grantable || r.held) {''')
edit(body,"role_chips(ctx, shown, &inks),","role_chips(ctx, shown, &inks, roles),")
edit(body,"fn role_chips<'a>(ctx: crate::ctx::Ctx<'a>, shown: &'a Shown, inks: &Inks)", """fn role_chips<'a>(ctx: crate::ctx::Ctx<'a>, shown: &'a Shown, inks: &Inks,
    roles: Vec<yapfast_core::application::RoleChoice>)""")
edit(body,"    for role in &profile.roles {",'''    let set_role = |role: &str, add| Message::Profile(Event::SetServerRole {
        place: ctx.state.selected.clone().unwrap_or_default(),
        user: profile.id.clone(), role: role.to_owned(), add,
    });
    let current: Vec<chat::ProfileRole> = if roles.is_empty() {
        profile.roles.clone()
    } else {
        roles.iter().filter(|c| c.held).map(|c| chat::ProfileRole {
            id: c.role.id.clone(), name: c.role.name.clone(), color: c.role.color,
        }).collect()
    };
    for role in &current {''')
edit(body,"text(role.name.as_str()).size(12).font(SEMIBOLD).color(ink)","text(role.name.clone()).size(12).font(SEMIBOLD).color(ink)")
# Keep the role name inert. Only the small trailing cross removes a role.
edit(body,"        let dot = role.color.map_or(faint, hex);",'''        let dot = role.color.map_or(faint, hex);
        let remove = roles.iter().any(|c| c.role.id == role.id && c.grantable)
            .then(|| button(text("×").size(14).color(faded(ink, 0.8)))
                .padding([1, 4])
                .style(move |_, status| button::Style {
                    background: matches!(status, button::Status::Hovered | button::Status::Pressed)
                        .then(|| faded(ink, 0.16).into()),
                    ..Default::default()
                })
                .on_press(set_role(&role.id, false)));''')
edit(body,"text(role.name.clone()).size(12).font(SEMIBOLD).color(ink)\n            ]",
          "text(role.name.clone()).size(12).font(SEMIBOLD).color(ink)\n            ]\n            .extend(remove.into_iter().map(Element::from))")
edit(body,"            border: crate::style::edge(faded(ink, 0.2), chip_radius),",'''            background: Some(faded(ink, 0.055).into()),
            border: crate::style::edge(faded(ink, 0.09), chip_radius),''')
edit(body,"        chips = chips.push(chip);",'''        chips = chips.push(chip);
    }
    if roles.iter().any(|c| c.grantable && !c.held) {
        let open = ctx.profiles.role_picker.as_ref() == Some(&profile.id);
        let quiet = move |_: &iced::Theme, status: button::Status| button::Style {
            background: Some(faded(ink, if matches!(status, button::Status::Hovered | button::Status::Pressed) {
                0.16
            } else { 0.055 }).into()),
            border: crate::style::edge(faded(ink, 0.09), chip_radius),
            ..Default::default()
        };
        chips = chips.push(button(text(if open { "×" } else { "+" }).size(15).color(ink))
            .padding([2, 8]).height(24).style(quiet)
            .on_press(Message::Profile(Event::RolePicker(profile.id.clone()))));
        if open {
            for c in roles.iter().filter(|c| c.grantable && !c.held) {
                chips = chips.push(button(text(format!("+ {}", c.role.name)).size(12).color(ink))
                    .padding([3, 6]).style(quiet).on_press(set_role(&c.role.id, true)));
            }
        }''')

# Resolve permissions and role IDs against the clicked voice room, even while
# reading a different text channel. sub_act already dispatches to menu.voice.
edit(members,"                self.voice_moderation(room, user, me, &mut choices);",'''                if self.state.discord_online && self.may_in_server(room, Permission::ManageRoles)
                    && self.role_choices(room, user).iter().any(|c| c.grantable) {
                    choices.push(MenuChoice::Roles);
                }
                self.voice_moderation(room, user, me, &mut choices);''')
edit("call/popups/person.rs","if choice == C::MoveTo {","if matches!(choice, C::MoveTo | C::Roles) {")
edit("person_menu.rs","MenuChoice::Roles => match (state.selected.as_deref(), user) {",
     "MenuChoice::Roles => match (voice.map(|(room, _)| room).or(state.selected.as_deref()), user) {")

# Count the RTP end marker once per outgoing frame after successful UDP send.
# The separate retransmission path does not increment this counter.
transport=Path("crates/yapfast-discord/src/stream_connection.rs")
edit(transport,"    video_packets: AtomicU64,","    video_frames: AtomicU64,\n    video_packets: AtomicU64,")
edit(transport,"            video_packets: AtomicU64::new(0),","            video_frames: AtomicU64::new(0),\n            video_packets: AtomicU64::new(0),")
edit(transport,"pub struct SentSoFar {","pub struct SentSoFar {\n    pub video_frames: u64,")
edit(transport,"            video_packets: load(&self.shared.video_packets),","            video_frames: load(&self.shared.video_frames),\n            video_packets: load(&self.shared.video_packets),")
edit(transport,"shared.video_packets.fetch_add(1, Ordering::Relaxed);",'''shared.video_packets.fetch_add(1, Ordering::Relaxed);
                                if packet.get(1).is_some_and(|byte| *byte & 0x80 != 0) {
                                    shared.video_frames.fetch_add(1, Ordering::Relaxed);
                                }''')
worker=core/"stream_worker.rs"
edit(worker,"    measured: (Instant, u64),","    measured: (Instant, u64, u64),")
edit(worker,"measured: (Instant::now(), 0),","measured: (Instant::now(), 0, 0),")
edit(worker,"let (since, before) = self.measured;","let (since, before, previous_frames) = self.measured;")
edit(worker,"self.measured = (Instant::now(), sent.video_bytes);",'''let frames = sent.video_frames.saturating_sub(previous_frames);
        let fps = ((frames * 1000 + milliseconds / 2) / milliseconds) as u32;
        self.measured = (Instant::now(), sent.video_bytes, sent.video_frames);''')
edit(worker,"    fn sending(\n        &mut self,\n        fps: u32,","    fn sending(\n        &mut self,")
edit(worker,"video.sending(self.fps, self.captured)","video.sending(self.captured)")
edit(stage,"/// One tile on the stage.",'''/// Encoder output and measured outgoing frames, refreshed by the stream worker.
pub(super) fn outgoing_badge(app: &App) -> Option<Element<'static, Message>> {
    let voice = &app.client.state().voice;
    if voice.sharing.as_ref()?.phase != SharePhase::Live { return None; }
    let stats = voice.link.as_ref()?.read().stream?;
    if stats.width == 0 || stats.height == 0 { return None; }
    let label = format!("{}×{}  ·  {} FPS", stats.width, stats.height, stats.fps);
    Some(container(text(label).size(12).font(crate::fonts::SEMIBOLD).color(Color::WHITE))
        .padding([0, 9]).height(26).align_y(Alignment::Center)
        .style(|_| rounded(GLASS, 13)).into())
}

/// One tile on the stage.''')
for f,condition,prefix in [(stage,"matches!(slot, Slot::OwnScreen)",""),("call/popout.rs","matches!(&popout.tile, Focus::OwnScreen)","stage::")]:
    edit(f,"    if let Some(viewers) = viewers {\n        tile = tile.top_right(viewers);",f'''    if {condition} && size.width >= 280.0
        && let Some(badge) = {prefix}outgoing_badge(app) {{
        tile = tile.top_right(badge);
    }}
    if let Some(viewers) = viewers {{
        tile = tile.top_right(viewers);''')
edit("call/corner.rs","    if let Some(viewers) = viewers {",'''    let viewers = if pip == Pip::Shared && size.width >= 310.0
        && let Some(badge) = crate::call::stage::outgoing_badge(app) {
        Some(row![badge].extend(viewers).spacing(5).align_y(Alignment::Center).into())
    } else { viewers };
    if let Some(viewers) = viewers {''')

# Defer the single click until the double-click gesture has had time to win.
call="call/mod.rs"
edit(call,"    pub focus: Option<Focus>,","    pub focus: Option<Focus>,\n    pending_grid: Option<std::time::Instant>,")
edit(call,"    Focus(Option<usize>),","""    Focus(Option<usize>),
    StreamClick,
    ReturnToGrid(std::time::Instant, Focus, Option<String>),""")
edit(call,"        Event::Focus(place) => {",'''        Event::StreamClick => {
            let Some(focus) = app.call.focus.clone() else { return Task::none(); };
            let room = voice.room.clone();
            let stamp = std::time::Instant::now();
            app.call.pending_grid = Some(stamp);
            return Task::perform(
                async { tokio::time::sleep(std::time::Duration::from_millis(330)).await },
                move |_| Message::Call(Event::ReturnToGrid(stamp, focus.clone(), room.clone())),
            );
        }
        Event::ReturnToGrid(stamp, focus, room) => {
            if app.call.pending_grid == Some(stamp) {
                app.call.pending_grid = None;
                if !app.call.full && app.call.focus.as_ref() == Some(&focus)
                    && voice.room == room && !app.call.stream_zoom.zoomed()
                    && crate::call::stage::stage_shown(app) {
                    crate::call::stage::focus_tile(app, None);
                }
            }
            return Task::none();
        }
        Event::Focus(place) => {
            app.call.pending_grid = None;''')
edit(call,"        Event::Full(full) => {","        Event::Full(full) => {\n            app.call.pending_grid = None;")
edit(stage,"        on_press = Message::Nothing;\n        tile = tile.on_double",'''        on_press = if matches!(slot, Slot::Stream(_) | Slot::OwnScreen)
            && !full && !app.call.stream_zoom.zoomed() {
            Message::Call(Event::StreamClick)
        } else { Message::Nothing };
        tile = tile.on_double''')
