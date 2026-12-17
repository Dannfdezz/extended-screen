"""Install the FastCord locale in the pinned, branded source tree before building."""
from pathlib import Path
import runpy

here = Path(__file__).resolve().parent

def edit(path, old, new):
    p = Path(path)
    text = p.read_text()
    assert text.count(old) == 1, (path, old)
    p.write_text(text.replace(old, new))


# Retain the identity and profile path of the existing Windows build.
service = '"io.github.Dannfdezz.CuelloCord"'
for file in ("crates/yapfast-discord/src/token.rs", "crates/yapfast-core/src/session/store.rs"):
    assert f'const SERVICE: &str = {service};' in Path(file).read_text()
assert f'const APP_ID: &str = {service};' in Path("src/main.rs").read_text()
assert 'ProjectDirs::from("io.github", "yapfast", "Yapfast")' in Path("crates/yapfast-core/src/lib.rs").read_text()

core = "crates/yapfast-core/src/i18n.rs"
edit(core, 'locale!("es-ES", "Español", "Spanish", OneOther, DayMonthYear),',
     'locale!("es-ES", "Español (España)", "Spanish", OneOther, DayMonthYear, translated),')
edit(core, '"pl", "ru", "uk"]', '"pl", "ru", "es-ES", "uk"]')
edit(core, 'assert!(!Language::from_code("es-ES").unwrap().is_offered());',
     'assert!(Language::from_code("es-ES").unwrap().is_offered());')
edit(core, 'tr_in(Language::from_code("es-ES").unwrap(), "Activity"),',
     'tr_in(Language::from_code("es-419").unwrap(), "Activity"),')
layout = "crates/yapfast-iced/src/layout.rs"
edit(layout, 'self.interface_language\n            .as_deref()',
     'self.interface_language\n            .as_deref()\n            .or(Some("es-ES"))')
edit(layout, 'if self.interface_language.is_none() {',
     'if self.interface_language.as_deref() == Some("system") {')
edit("crates/yapfast-iced/src/settings/pages/mod.rs",
     'let chosen = match place.checked_sub(1) {\n                    None => None,',
     'let chosen = match place.checked_sub(1) {\n                    None => Some("system"),')

# Match each English source key after the branding pass, including strings
# containing links or legal names which are intentionally left alone.
edit("scripts/i18n", 'LANGUAGES = {', 'LANGUAGES = {\n    "es-ES": ("Spanish", "one-other"),')
m = runpy.run_path("scripts/i18n")
texts = m["collect"]()
entries, _ = m["parse_po"](here / "es-ES.po")
out = [m["header_for"]("es-ES", "Spanish", "one-other")]
for key, (plural, files) in sorted(texts.items(), key=m["sort_key"]):
    context, source = key
    original = (context, source.replace("FastCord", "Yapfast"))
    forms = entries[original]["forms"]
    assert all(forms.get(i) for i in range(2 if plural else 1)), key
    m["write_entry"](out, key, plural, files, forms, 2)
target = m["TRANSLATIONS"] / "es-ES/LC_MESSAGES/yapfast-ui.po"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text("\n".join(out))
m["write_pot"](texts)
m["LANGUAGES"].clear()
m["LANGUAGES"]["es-ES"] = ("Spanish", "one-other")
assert not m["check"](texts)
assert len(texts) == len(entries) and len(entries) > 2500

p = Path("scripts/package-windows.py")
s = p.read_text().replace('f"Yapfast-{version}', 'f"FastCord-{version}')
i = s.index('        (package / "README.txt").write_text(')
j = s.index('        (package / "FastCord.cmd").write_text(', i)
guide = """FastCord para Windows 10 y 11 de 64 bits

Cierra CuelloCord o cualquier versión anterior, también en la bandeja del sistema.
Extrae el ZIP completo en una carpeta y abre FastCord.exe. Mantén juntos los archivos.
FastCord utiliza el mismo perfil de Windows que CuelloCord. Mantén la misma cuenta
de Windows y la misma carpeta de datos. No cierres sesión antes de actualizar.
Si Discord ha invalidado la sesión, tendrás que iniciar sesión de nuevo.
Comparte únicamente el ZIP de distribución. Nunca envíes tus datos de usuario.

Puedes cambiar el idioma en Ajustes de usuario > Idioma y hora.
StreamStretch estira las transmisiones estrechas al ancho del reproductor.
Para desactivarlo, inicia la aplicación con YAPFAST_STRETCH_STREAMS=0.
Si se cierra al arrancar, FastCord.cmd permite leer el error en la consola.

Basado en Yapfast, bajo la licencia GNU GPL v3 o posterior.
Consulta LICENSE.txt, SOURCE.txt y la carpeta de licencias de terceros.
"""
s = s[:i] + '        (package / "README.txt").write_text(' + repr(guide) + ', encoding="utf-8")\n' + s[j:]
s = s.replace("FastCord exited with an error.", "FastCord se ha cerrado con un error.")
compile(s, str(p), "exec")
p.write_text(s)
