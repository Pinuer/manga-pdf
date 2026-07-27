import argparse
import os
import shutil
import sys

from manga_pdf.imagenes import descargar_imagenes
from manga_pdf.convertir import convertir_a_jpg
from manga_pdf.pdf import crear_pdf

CARPETA_TEMP_RAW = "_temp_imagenes_raw"
CARPETA_TEMP_JPG = "_temp_imagenes_jpg"


def _nombre_disponible(salida_pdf):
    # antes esto pisaba el pdf viejo sin avisar y una vez perdi un capitulo
    # que tenia guardado por las dudas. ahora si ya existe le suma _1, _2...
    if not os.path.exists(salida_pdf):
        return salida_pdf

    base, ext = os.path.splitext(salida_pdf)
    i = 1
    while True:
        candidato = f"{base}_{i}{ext}"
        if not os.path.exists(candidato):
            return candidato
        i += 1


def procesar(url, salida_pdf, limpiar_temp=True):
    print(f"\n[1/3] Descargando imagenes desde:\n  {url}\n")
    rutas = descargar_imagenes(url, CARPETA_TEMP_RAW)

    if not rutas:
        print("No se encontraron imagenes en la pagina.", file=sys.stderr)
        return ""

    print(f"\n[2/3] Convirtiendo {len(rutas)} imagenes a jpg...\n")
    convertir_a_jpg(CARPETA_TEMP_RAW, CARPETA_TEMP_JPG)

    salida_pdf = _nombre_disponible(salida_pdf)

    print("\n[3/3] Armando PDF...\n")
    ruta_pdf = crear_pdf(CARPETA_TEMP_JPG, salida_pdf)

    if limpiar_temp:
        shutil.rmtree(CARPETA_TEMP_RAW, ignore_errors=True)
        shutil.rmtree(CARPETA_TEMP_JPG, ignore_errors=True)

    return ruta_pdf


def main():
    parser = argparse.ArgumentParser(description="Descargador de manga/webtoon a PDF")
    parser.add_argument("--url", help="URL del capitulo")
    parser.add_argument("--salida", help="nombre del pdf de salida")
    parser.add_argument("--mantener-temp", action="store_true", help="no borrar las carpetas temporales")
    args = parser.parse_args()

    url = args.url
    salida = args.salida

    if not url:
        print("=== Descargador de manga/webtoon a PDF ===\n")
        url = input("Pega el link del capitulo: ").strip()
        if not url:
            print("no ingresaste ningun link", file=sys.stderr)
            sys.exit(1)
        salida = salida or input("Nombre del PDF de salida (Enter para 'webtoon.pdf'): ").strip()

    salida = salida or "webtoon.pdf"
    if not salida.lower().endswith(".pdf"):
        salida += ".pdf"

    ruta = procesar(url, salida, limpiar_temp=not args.mantener_temp)
    if ruta:
        print(f"\nListo. PDF generado en: {os.path.abspath(ruta)}")


if __name__ == "__main__":
    main()