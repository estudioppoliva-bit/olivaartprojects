# Herramientas de producción de Kalla Connect

Las usa la tarea programada "Kalla Connect: producir publicaciones" para convertir las propuestas aprobadas en la app (estado "preparando") en videos y láminas.

- `python3 build_reel.py brief.json SALIDA [voz.mp3]` → reel 1080x1920 (70/30, koi oficial que ondula, subtítulos, música original).
- `python3 build_carrusel.py brief.json SALIDA` → láminas 1080x1350.
- Requisitos: ffmpeg, Python 3 con playwright (chromium) y numpy.

Reglas de marca: decir "oficina", nunca "bufete"; koi oficial y logo K sin cambios; voz Daniela (ElevenLabs, voice_id NUEuVCKSYxEA5YrK3kmx, eleven_v4); composición 70/30, nunca dividir la pantalla a la mitad.

## Copia de seguridad de la app
`app/index.html` es el código de la app "Kalla Connect Prospectos" (artefacto de Claude, slug 5a8b337a-a422-4c6a-b6f9-880960074966, https://claude.ai/artifact/CBUyMZutvBBYMozrpt9qK3). Los datos (oficinas, correos, publicaciones) viven en la base de datos del artefacto.
