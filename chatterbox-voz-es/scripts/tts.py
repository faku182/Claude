#!/usr/bin/env python3
"""Narración y clonación de voz en español con Chatterbox Multilingual V3.

Uso típico:
  # Narración con la voz por defecto del modelo
  python tts.py --texto-archivo guion.txt --salida narracion.wav

  # Clonación: la voz sale del audio de referencia (10 s, limpio, un solo hablante)
  python tts.py --texto-archivo guion.txt --ref mi_voz.wav --salida narracion.wav

  # Verificar el entorno sin descargar ni generar nada
  python tts.py --verificar

Por qué parte el texto en trozos: `generate()` de Chatterbox corta a 1000 tokens de
voz (~40 s). Un guion largo se truncaría sin avisar, así que se sintetiza oración por
oración (agrupadas hasta --max-chars) y se concatena el audio con una pausa corta.
"""
import argparse
import importlib.util
import re
import sys
from pathlib import Path


def _subpartir(frase: str, max_chars: int) -> list[str]:
    """Corta una oración larga en comas/punto y coma, y en último caso en un espacio."""
    if len(frase) <= max_chars:
        return [frase]
    trozos, actual = [], ""
    for pedazo in re.split(r"(?<=[,;:])\s+", frase):
        if len(actual) + len(pedazo) + 1 <= max_chars:
            actual = f"{actual} {pedazo}".strip()
            continue
        if actual:
            trozos.append(actual)
        actual = pedazo
        while len(actual) > max_chars:
            corte = actual.rfind(" ", 0, max_chars)
            corte = corte if corte > 0 else max_chars
            trozos.append(actual[:corte].strip())
            actual = actual[corte:].strip()
    if actual:
        trozos.append(actual)
    return trozos


def partir_texto(texto: str, max_chars: int = 240) -> list[str]:
    """Parte `texto` en trozos de hasta `max_chars`, cortando en fin de oración.

    Una línea en blanco entre párrafos es un límite duro: un trozo nunca mezcla dos
    párrafos, así el locutor hace una pausa donde el guion la marca. Una oración más
    larga que el máximo se corta en comas/punto y coma y, si aun así no alcanza, en
    un espacio. Nunca se corta una palabra a la mitad.
    """
    texto = re.sub(r"[ \t]+", " ", texto.replace("\r", "")).strip()
    resultado: list[str] = []
    for parrafo in re.split(r"\n\s*\n", texto):
        parrafo = parrafo.replace("\n", " ").strip()
        if not parrafo:
            continue
        # Corta después de . ! ? … seguidos de espacio. Una abreviatura con punto
        # ("Sr.") provoca un corte de más: ver references/guion-y-referencia.md.
        actual = ""
        for oracion in re.split(r"(?<=[.!?…])\s+", parrafo):
            for parte in _subpartir(oracion.strip(), max_chars):
                if actual and len(actual) + len(parte) + 1 > max_chars:
                    resultado.append(actual)
                    actual = parte
                else:
                    actual = f"{actual} {parte}".strip()
        if actual:
            resultado.append(actual)
    return resultado


def elegir_dispositivo(pedido: str) -> str:
    import torch

    if pedido != "auto":
        return pedido
    if torch.cuda.is_available():
        return "cuda"
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def verificar() -> int:
    """Informa qué falta para poder generar audio. No descarga nada."""
    ok = True
    for modulo in ("torch", "torchaudio", "chatterbox"):
        if importlib.util.find_spec(modulo) is None:
            print(f"FALTA  {modulo}")
            ok = False
        else:
            print(f"ok     {modulo}")
    if importlib.util.find_spec("torch") is not None:
        import torch

        print(f"       torch {torch.__version__} | cuda={torch.cuda.is_available()}")
        if not torch.cuda.is_available():
            print(
                "AVISO  Sin GPU NVIDIA el modelo multilingüe (500M) corre en CPU y es "
                "lento: contá con varios segundos de cómputo por cada segundo de audio."
            )
    if not ok:
        print("\nInstalar con:  pip install chatterbox-tts")
    return 0 if ok else 1


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    fuente = p.add_mutually_exclusive_group()
    fuente.add_argument("--texto", help="Texto a locutar (entre comillas).")
    fuente.add_argument("--texto-archivo", help="Archivo .txt (UTF-8) con el guion.")
    p.add_argument("--salida", default="salida.wav", help="WAV de salida (por defecto salida.wav).")
    p.add_argument("--ref", help="Audio de referencia para clonar la voz (~10 s, WAV/MP3/FLAC).")
    p.add_argument("--idioma", default="es", help="Código de idioma (por defecto es).")
    p.add_argument("--modelo-t3", default="v3", help="Checkpoint T3: v3 (recomendado) o v2.")
    p.add_argument("--ckpt-dir", help="Carpeta local con los pesos (evita descargar de Hugging Face).")
    p.add_argument("--dispositivo", default="auto", choices=["auto", "cuda", "mps", "cpu"])
    p.add_argument("--exaggeration", type=float, default=0.5, help="Expresividad 0.25-2.0 (0.5 neutro).")
    p.add_argument("--cfg-weight", type=float, default=0.5, help="Ritmo/adherencia. Bajar a 0 si el acento de la referencia no coincide.")
    p.add_argument("--temperatura", type=float, default=0.8)
    p.add_argument("--max-chars", type=int, default=240, help="Largo máximo por trozo.")
    p.add_argument("--pausa-ms", type=int, default=350, help="Silencio entre trozos.")
    p.add_argument("--semilla", type=int, help="Semilla para repetir exactamente el resultado.")
    p.add_argument("--solo-partir", action="store_true", help="Muestra cómo se partiría el texto y termina (no requiere torch).")
    p.add_argument("--verificar", action="store_true", help="Revisa dependencias y GPU, y termina.")
    a = p.parse_args()

    if a.verificar:
        return verificar()

    if a.texto_archivo:
        texto = Path(a.texto_archivo).read_text(encoding="utf-8")
    elif a.texto:
        texto = a.texto
    else:
        p.error("Indicá --texto o --texto-archivo.")

    trozos = partir_texto(texto, a.max_chars)
    if not trozos:
        p.error("El texto está vacío.")

    if a.solo_partir:
        for i, t in enumerate(trozos, 1):
            print(f"[{i}/{len(trozos)}] ({len(t)} car.) {t}")
        return 0

    if a.ref and not Path(a.ref).is_file():
        p.error(f"No existe el audio de referencia: {a.ref}")

    if importlib.util.find_spec("chatterbox") is None:
        print("Chatterbox no está instalado. Ejecutá: pip install chatterbox-tts", file=sys.stderr)
        return 1

    import torch
    import torchaudio as ta
    from chatterbox.mtl_tts import SUPPORTED_LANGUAGES, ChatterboxMultilingualTTS

    if a.idioma.lower() not in SUPPORTED_LANGUAGES:
        p.error(f"Idioma no soportado: {a.idioma}. Disponibles: {', '.join(SUPPORTED_LANGUAGES)}")

    if a.semilla is not None:
        torch.manual_seed(a.semilla)

    dispositivo = elegir_dispositivo(a.dispositivo)
    print(f"Dispositivo: {dispositivo} | trozos: {len(trozos)}", file=sys.stderr)

    if a.ckpt_dir:
        modelo = ChatterboxMultilingualTTS.from_local(a.ckpt_dir, dispositivo, t3_model=a.modelo_t3)
    else:
        modelo = ChatterboxMultilingualTTS.from_pretrained(device=dispositivo, t3_model=a.modelo_t3)

    # La referencia se procesa una sola vez; los trozos siguientes reutilizan las
    # condiciones, lo que además mantiene la misma voz de principio a fin.
    if a.ref:
        modelo.prepare_conditionals(a.ref, exaggeration=a.exaggeration)

    pausa = torch.zeros(1, int(modelo.sr * a.pausa_ms / 1000))
    audios = []
    for i, trozo in enumerate(trozos, 1):
        print(f"[{i}/{len(trozos)}] {trozo[:70]}{'…' if len(trozo) > 70 else ''}", file=sys.stderr)
        wav = modelo.generate(
            trozo,
            language_id=a.idioma,
            exaggeration=a.exaggeration,
            cfg_weight=a.cfg_weight,
            temperature=a.temperatura,
        )
        audios.append(wav.cpu() if wav.dim() == 2 else wav.cpu().unsqueeze(0))
        if i < len(trozos):
            audios.append(pausa)

    final = torch.cat(audios, dim=1)
    salida = Path(a.salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    ta.save(str(salida), final, modelo.sr)
    print(f"Listo: {salida} ({final.shape[1] / modelo.sr:.1f} s, {modelo.sr} Hz)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
