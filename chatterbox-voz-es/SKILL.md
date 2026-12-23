---
name: chatterbox-voz-es
description: Genera audio de voz en español (narración / locución / text-to-speech) y clona una voz a partir de un audio de referencia usando Chatterbox Multilingual V3, un modelo abierto que corre en la máquina del usuario. Usar siempre que el usuario pida locutar o narrar un guion en español, convertir texto a voz o a audio, hacer el "voice-over" de un video o reel, generar un WAV con una voz, o clonar su propia voz (o la de alguien que lo autorizó) a partir de una muestra, aunque no mencione Chatterbox. No usar para inglés solamente (hay modelos Turbo/Nano más rápidos) ni para transcribir audio a texto.
---

# Narración y clonación de voz en español con Chatterbox

Chatterbox Multilingual V3 (500M de parámetros, MIT) sintetiza voz en 23 idiomas, español incluido. Este skill envuelve el modelo en un script que maneja lo que el modelo solo no resuelve: guiones largos, voz consistente de punta a punta y verificación del entorno.

Los modelos Turbo y Nano de Chatterbox son **solo inglés**; no sirven para español. Por eso el skill usa siempre el multilingüe.

## Antes de empezar: verificar el entorno

```bash
python scripts/tts.py --verificar
```

Muestra qué falta (torch, torchaudio, chatterbox) y si hay GPU. Si falta algo: `pip install chatterbox-tts` (idealmente en un entorno virtual con Python 3.10–3.12; las dependencias están fijadas, por ejemplo `torch==2.6.0`, y pueden chocar con otros proyectos).

Sin GPU NVIDIA (o Apple Silicon con `mps`) el modelo corre en CPU y es lento. Si el usuario solo tiene CPU, avisarle antes de lanzar un guion largo y ofrecer probar primero con un párrafo.

La primera ejecución descarga los pesos (~2 GB) desde Hugging Face. Si el entorno no tiene salida a `huggingface.co`, hay que descargar los pesos en otra máquina y usar `--ckpt-dir`.

## Flujo

### 1. Preparar el texto

Escribir el guion como se **dice**, no como se escribe: el modelo lee lo que ve y suele tropezar con cifras, siglas y abreviaturas. Ver `references/guion-y-referencia.md` para las reglas concretas (números en palabras, siglas, abreviaturas, comas para marcar pausas).

Para ver cómo se va a partir antes de gastar cómputo:

```bash
python scripts/tts.py --texto-archivo guion.txt --solo-partir
```

### 2. Narración con la voz por defecto

```bash
python scripts/tts.py --texto-archivo guion.txt --salida narracion.wav
```

### 3. Clonación de voz

```bash
python scripts/tts.py --texto-archivo guion.txt --ref mi_voz.wav --salida narracion.wav
```

La calidad depende casi por completo del audio de referencia: unos 10 segundos, un solo hablante, sin música ni ruido ni eco, hablando natural. Cómo prepararlo con `ffmpeg`, en `references/guion-y-referencia.md`.

**Consentimiento:** clonar solo la voz del propio usuario o la de una persona que lo autorizó. Si el pedido es imitar a un tercero sin su permiso (una figura pública, un colega, un cliente), no seguir y explicar por qué. El audio generado lleva una marca de agua inaudible (Perth) que el modelo agrega solo; no intentar quitarla.

### 4. Ajustar y devolver el resultado

Escuchar es lo único que valida una voz; no hay forma de comprobarla leyendo el texto. Entregar la ruta del WAV y decir qué parámetros se usaron para poder repetirlo (`--semilla` fija el resultado).

| Síntoma | Qué probar |
|---|---|
| Suena plano, sin énfasis | `--exaggeration 0.7` (hasta ~1.0; valores altos aceleran y pueden distorsionar) |
| Habla demasiado rápido | `--cfg-weight 0.3` |
| Acento raro o "extranjero" al clonar | `--cfg-weight 0` y usar una referencia grabada en español |
| Repite o inventa palabras | Bajar `--temperatura` a 0.6 y achicar `--max-chars` a ~160 |
| Un trozo salió mal | Reintentar con otra `--semilla`; no hace falta regenerar todo |

## Notas sobre el resultado

- El español es genérico (`es`); no hay variante rioplatense. El **acento sale del audio de referencia**: una referencia rioplatense produce una locución rioplatense, la de defecto suena neutra.
- Existen finetunes dedicados de español (Latam y España) en Hugging Face (`ResembleAI/Chatterbox-Multilingual-es-mx-latam`, `…-es-es`). Este script no los carga por defecto; solo se pueden usar con `--ckpt-dir` si el repo trae la misma estructura de archivos, algo que no se verificó.
- El proyecto original está retirado (sin soporte ni actualizaciones desde agosto de 2026): si algo falla por versiones de dependencias, es un problema esperable, no del guion.

## Qué no hace

No transcribe audio, no edita ni mezcla video, no agrega música. Genera el WAV de la voz; el resto se hace con otra herramienta.
