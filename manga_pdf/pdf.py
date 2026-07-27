# arma el pdf final juntando todas las jpg de una carpeta en orden

import os
from PIL import Image


def crear_pdf(carpeta_entrada="imagenes_jpg", salida_pdf="webtoon.pdf"):
    imagenes = sorted(
        os.path.join(carpeta_entrada, f)
        for f in os.listdir(carpeta_entrada)
        if f.lower().endswith(".jpg")
    )

    if not imagenes:
        print("No se encontraron imagenes.")
        return ""

    lista_img = [Image.open(img).convert("RGB") for img in imagenes]
    lista_img[0].save(salida_pdf, save_all=True, append_images=lista_img[1:])
    print(f"PDF creado: {salida_pdf}")
    return salida_pdf