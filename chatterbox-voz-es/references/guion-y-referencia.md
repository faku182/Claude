# Guion y audio de referencia

## Preparar el guion para que suene bien

El modelo no normaliza el texto: pronuncia lo que lee. Reescribir antes de sintetizar:

| En el texto | Escribir para locución |
|---|---|
| `1.250.000` | `un millón doscientos cincuenta mil` |
| `21%` | `veintiuno por ciento` |
| `$ 15.000` | `quince mil pesos` |
| `2026` | `dos mil veintiséis` |
| `Dr.`, `Sr.`, `Cdor.` | `doctor`, `señor`, `contador` |
| `S.A.`, `S.R.L.` | `sociedad anónima`, `sociedad de responsabilidad limitada` |
| `ARCA`, `IVA` (siglas que se dicen como palabra) | Dejarlas tal cual; si salen deletreadas, escribirlas `Arca`, `Iva` |
| `CUIT`, `DDJJ` (se deletrean o se expanden) | `cuit` / `declaración jurada`; para deletrear: `C U I T` |
| `p. ej.`, `etc.` | `por ejemplo`, `etcétera` |
| Palabras en inglés (marcas, "tips") | Si salen mal, escribirlas como suenan en español (p. ej. `reel` → `ril`) y ajustar escuchando |

Puntuación como dirección de actor:

- La coma marca una pausa breve; el punto, una pausa más larga y bajada de tono.
- Una oración de más de ~35 palabras suele perder naturalidad: partirla.
- Los signos de pregunta y exclamación de apertura (`¿ ¡`) ayudan a la entonación.
- Una línea en blanco entre párrafos fuerza un corte: el trozo siguiente arranca con su propia pausa (`--pausa-ms`).

El script parte por fin de oración. Abreviaturas con punto (`Sr.`) pueden provocar un corte de más; si pasa, expandirlas como arriba.

## Audio de referencia para clonar

Lo que conviene: ~10 segundos (más de 10 no aporta; solo se usan los primeros 10), un solo hablante, habla natural y continua, micrófono cercano, sin música de fondo, sin eco, sin ruido de ventilador.

Convertir cualquier grabación a un WAV mono apto, recortando 10 segundos desde el segundo 3 (ajustar `-ss` para saltear silencios o muletillas de inicio):

```bash
ffmpeg -i grabacion.m4a -ss 3 -t 10 -ac 1 -ar 24000 mi_voz.wav
```

Para limpiar ruido de fondo moderado:

```bash
ffmpeg -i grabacion.m4a -ss 3 -t 10 -ac 1 -ar 24000 -af "highpass=f=80,afftdn=nf=-25" mi_voz.wav
```

Reglas prácticas:

- **Idioma de la referencia = idioma del guion.** Una referencia en inglés con texto en español hereda acento inglés; si no hay otra opción, `--cfg-weight 0` lo atenúa.
- **El acento y el tono de la referencia se heredan.** Si la muestra es de alguien hablando muy bajo, cansado o muy rápido, la locución sale así.
- Probar con dos o tres referencias distintas de la misma persona y quedarse con la mejor: el cambio es grande.
