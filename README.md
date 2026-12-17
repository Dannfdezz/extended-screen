# FastCord para Windows x64

Versión personalizada y no oficial de [Yapfast](https://github.com/yapfast/yapfast) para Discord, con StreamStretch, icono personalizado y español de España por defecto. El código de la aplicación y las modificaciones se distribuyen bajo GPL-3.0 o posterior.

## Descargar y actualizar

1. En [GitHub Actions](https://github.com/Dannfdezz/extended-screen/actions/workflows/cuellocord.yml), abre la compilación correcta de FastCord y descarga **FastCord-Portable**.
2. Cierra la versión anterior por completo, también en la bandeja del sistema. Deja iniciada tu sesión.
3. Extrae el ZIP completo y abre **FastCord.exe**. El proceso auxiliar de complementos debe permanecer junto al programa.

Para mantener las cuentas de CuelloCord, FastCord conserva el identificador de almacenamiento de Windows y la ruta de datos de esa versión. Usa el mismo usuario de Windows. Si antes utilizabas una ruta personalizada con `--data-dir`, mantén esa ruta. Las sesiones revocadas o caducadas requieren volver a entrar. Comparte únicamente la distribución original, nunca tu carpeta de datos.

## Idiomas

Elige una de las 20 opciones en **Ajustes de usuario → Idioma y hora**. La elección se guarda en el perfil. También puedes seguir el idioma del sistema.

- Español de España y de Latinoamérica, inglés de Estados Unidos y del Reino Unido, portugués de Brasil y de Portugal.
- Alemán, francés, italiano, neerlandés, sueco, turco, polaco, ruso, ucraniano y bielorruso.
- Chino simplificado y tradicional, japonés y coreano.

Se conservan los catálogos de la revisión original y se añaden traducciones con ayuda de modelos de Argos Translate y revisión manual parcial. Las dos variantes de español comparten una base con cambios de vocabulario regional. El bielorruso sigue incompleto. Pueden aparecer términos en inglés o traducciones imprecisas. Los mensajes de otros usuarios conservan su idioma.

## StreamStretch

Las transmisiones horizontales recibidas más estrechas que 16:9 se adaptan al reproductor cuando este es más ancho. La imagen se estira sin recortar los bordes. No se altera la señal emitida. Las cámaras y las transmisiones verticales o de 16:9 conservan su formato. Las bandas que ya forman parte del vídeo se mantienen. Para desactivarlo, inicia FastCord con la variable de entorno `YAPFAST_STRETCH_STREAMS=0`.

## Compilación y fuentes

El flujo de Windows usa la [revisión fijada de Yapfast con traducciones](https://github.com/yapfast/yapfast/tree/f7db7de244d9ca040517ae5795d03ea5fa268ff9). Aplica `patches/StreamStretch.patch`, integra la marca y el catálogo `fastcord/es-ES.po`, comprueba el identificador del perfil y verifica el catálogo antes de compilar. El artefacto **FastCord-Windows-x64** incluye las fuentes correspondientes, la distribución y sus sumas SHA-256.

Las pruebas de inicio de Windows y de proporciones de vídeo no requieren cuentas reales. Una llamada en directo y la recuperación de una sesión personal dependen del equipo del usuario.
