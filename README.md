# TickBrief

¿En qué minuto se acumularon más avisos de retraso en tu servidor de Minecraft Java?
TickBrief lee un registro en tu equipo y resume los avisos `Can't keep up!` del hilo
del servidor. Puedes compartir el resumen sin copiar el chat, las direcciones IP
ni la ruta del archivo. Las horas de los avisos sí aparecen en el informe.

## Pruébalo con el ejemplo

Solo necesitas Python 3.10 o posterior. Desde la carpeta del proyecto ejecuta

```console
python tickbrief.py example.txt
```

El ejemplo contiene cuatro líneas ficticias. Dos avisos ocurrieron durante el mismo minuto.

```text
3 warnings / 4 lines
P95 delay: 3650 ms
Peak: 3650 ms (73 ticks) at D+0 21:05:54
Busiest minute: D+0 21:05 (2 warnings)
```

Para investigar ese pico, revisa en privado lo que ocurrió justo antes de las 21:05:54.
El resumen por sí solo no identifica la causa del retraso.

## Analiza tu servidor

```console
python tickbrief.py "logs/latest.log"
python tickbrief.py "logs/2026-01-15-1.log.gz" --json
python tickbrief.py "logs/latest.log" --fail-ms 3000
```

Usa `-` como archivo para leer desde la entrada estándar. El programa devuelve
`0` si termina normalmente, `1` si el pico alcanza o supera el umbral indicado y
`2` si fallan los argumentos o la lectura. Sin coincidencias, el JSON devuelve
`null` en `peak`, `busiest` y `p95_ms`.

### Cómo interpretar los resultados

- **P95** toma el percentil 95 por rango más cercano de los retrasos registrados.
  Solo incluye avisos reconocidos. No permite calcular los TPS medios del servidor.
- **Peak** muestra el aviso de mayor retraso y los ticks que indica esa línea.
  **Busiest minute** agrupa avisos por minuto. En ambos casos gana el primer empate.
- **D+0** comienza con el primer aviso. Cada retroceso del reloj entre avisos
  suma un día. Los cambios de hora, los registros desordenados y los días sin
  avisos pueden distorsionar este contador.
- Se reconoce el prefijo `[HH:MM:SS] [Server thread/WARN]:` con el texto en inglés
  del ejemplo y una variante antigua. Los formatos personalizados o traducidos
  pueden producir cero coincidencias incluso cuando hay retrasos.

## Pruebas y contribuciones

Ejecuta `python -m unittest -v` desde la raíz. Para proponer otro formato, incluye
una sola línea inventada que reproduzca el patrón y el resultado esperado.
Evita adjuntar registros reales, nombres de jugadores o direcciones de red.

Proyecto inicial creado con ayuda de Codex. Licencia [MIT](LICENSE).
