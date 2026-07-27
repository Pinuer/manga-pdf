# Descargador de manga/webtoon a PDF

Script para bajar un capítulo de manga/webtoon y armar el PDF, en un solo paso.
Hace 3 cosas:

1. Descarga las imágenes del capítulo desde su URL (`manga_pdf/imagenes.py`)
2. Convierte las imágenes (webp, png, etc.) a jpg (`manga_pdf/convertir.py`)
3. Arma el PDF final con todo en orden (`manga_pdf/pdf.py`)

Las carpetas temporales se borran solas al terminar (a menos que le pases `--mantener-temp`, por ejemplo si querés revisar si bajó alguna imagen rota antes de confiar en el pdf).

## Instalación

```bash
git clone https://github.com/Pinuer/manga-pdf.git
cd manga-pdf
pip install -r requirements.txt
```

Si el sitio carga las imágenes con JS (no vienen en el html directo), el script cae solo al modo con navegador. Para eso hace falta instalar chromium una vez:

```bash
playwright install chromium
```

## Uso

Modo más simple, te pregunta el link:

```bash
python main.py
```

O directo por argumentos:

```bash
python main.py --url "https://www.ejemplo.com/leer/capitulo/2/" --salida capitulo2.pdf
```

`--mantener-temp` si no querés que borre las carpetas temporales con las imágenes originales y las convertidas.

Si ya existe un pdf con ese nombre no lo pisa, guarda uno nuevo como `capitulo2_1.pdf`, `capitulo2_2.pdf`, etc.

## Cosas que sé que fallan / a tener en cuenta

- Solo agarra imágenes que estén en el `<img>` del html o que playwright pueda ver después de scrollear. Si el sitio hace algo más raro (canvas, imágenes por WebSocket, etc.) no va a andar.
- Si el sitio tiene captcha o bloquea el scraping directamente no hay mucho que hacer desde acá.
- El filtro de "esto parece publicidad" es una heurística nomás (tamaño + proporción ancho/alto). Puede colarse algún banner o, al revés, descartar una página válida si es muy panorámica (spreads de dos páginas, por ejemplo). Si pasa eso, correr con `--mantener-temp` y revisar la carpeta `_temp_imagenes_raw` para ver qué bajó realmente.
- No maneja sitios con login/paywall.
