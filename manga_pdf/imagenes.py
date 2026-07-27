# Descarga las imagenes de un capitulo de manga/webtoon a partir de la url.
#
# arranco solo con requests+bs4 pero varios sitios cargan todo con JS asi que
# le agregue el modo con playwright como fallback. si conoces el sitio y
# sabes que es SPA podes forzar modo="js" directo y ahorrarte el intento con
# requests que total va a fallar
#
# (necesita "pip install playwright" + "playwright install chromium" para el modo js)

import os
import time
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from PIL import Image
from io import BytesIO

HEADERS_BASE = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
}

# atributos donde los sitios suelen esconder la url real (lazy loading)
ATRIBUTOS_IMG = ("src", "data-src", "data-lazy-src", "data-original", "data-srcset", "srcset")

# 8kb - con esto filtro iconos y logos de header/footer que igual bs4 agarra.
# lo baje de 15kb porque habia paginas con capitulos en baja calidad que se
# descartaban solas
TAMANO_MINIMO_BYTES = 8_000

# dominios de ads/afiliados, esto lo fui armando a mano viendo que basura
# aparecia mezclada con las paginas del capitulo. seguro falta alguno nuevo
DOMINIOS_BLOQUEADOS = (
    "alicdn.com", "aliexpress", "ae01.", "ae04.",
    "doubleclick.net", "googlesyndication.com", "googleadservices.com",
    "google-analytics.com", "googletagmanager.com",
    "exoclick.com", "juicyads.com", "adnxs.com",
    "taboola.com", "outbrain.com", "amazon-adsystem.com",
    "criteo.com", "criteo.net", "popads.net", "propellerads.com",
    "adsterra.com", "revcontent.com", "mgid.com", "bidgear.com",
    "clickadu.com", "trafficjunky", "exdynsrv.com",
)

# una pagina de manga/webtoon casi siempre es mas alta que ancha, si se pasa
# de esto probablemente es un banner. 1.3 lo saque probando, si empieza a
# comerse paginas validas subirlo un poco
PROPORCION_MAXIMA_ANCHO_ALTO = 1.3


def _es_dominio_bloqueado(img_url):
    url_lower = img_url.lower()
    return any(dominio in url_lower for dominio in DOMINIOS_BLOQUEADOS)


def _extraer_url_desde_atributos(get_attr):
    # get_attr recibe el nombre del atributo y devuelve el valor (o None)
    # sirve tanto para tags de bs4 como para elementos de playwright
    for attr in ATRIBUTOS_IMG:
        valor = get_attr(attr)
        if not valor:
            continue
        if "srcset" in attr:
            candidatos = [c.strip().split(" ")[0] for c in valor.split(",") if c.strip()]
            if candidatos:
                return candidatos[-1]  # la ultima suele ser la de mas resolucion
        else:
            return valor.strip()
    return None


def _nombre_desde_url(img_url, indice):
    nombre_original = img_url.split("/")[-1].split("?")[0]
    if not nombre_original or "." not in nombre_original:
        nombre_original = f"pagina_{indice}.jpg"
    return f"{indice:03d}_{nombre_original}"


def _parece_publicidad(img_data):
    # heuristica simple, banners suelen ser mucho mas anchos que altos.
    # no es perfecta, en algun sitio con paginas dobles (spread) esto capaz
    # descarta algo que en realidad era valido, ojo con eso
    try:
        with Image.open(BytesIO(img_data)) as im:
            ancho, alto = im.size
    except Exception:
        return False  # si no la puedo abrir prefiero no descartarla

    if alto == 0:
        return True
    return (ancho / alto) > PROPORCION_MAXIMA_ANCHO_ALTO


def _descargar_urls(urls, carpeta_salida, session):
    os.makedirs(carpeta_salida, exist_ok=True)
    rutas = []
    for i, img_url in enumerate(urls, start=1):
        if _es_dominio_bloqueado(img_url):
            print(f"  descartada (dominio ads): {img_url}")
            continue

        try:
            resp = session.get(img_url, timeout=30)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"  no se pudo bajar {img_url}: {e}")
            continue

        img_data = resp.content
        if len(img_data) < TAMANO_MINIMO_BYTES:
            continue

        if _parece_publicidad(img_data):
            print(f"  descartada (parece banner): {img_url}")
            continue

        ruta = os.path.join(carpeta_salida, _nombre_desde_url(img_url, i))
        with open(ruta, "wb") as f:
            f.write(img_data)
        rutas.append(ruta)

    return rutas


def _descargar_con_requests(url, carpeta_salida):
    parsed = urlparse(url)
    origen = f"{parsed.scheme}://{parsed.netloc}"

    headers = dict(HEADERS_BASE)
    headers["Referer"] = origen

    session = requests.Session()
    session.headers.update(headers)

    response = session.get(url, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    urls_imagenes = []
    for img in soup.find_all("img"):
        img_url = _extraer_url_desde_atributos(img.get)
        if not img_url:
            continue
        img_url = urljoin(url, img_url)
        if img_url.startswith("http"):
            urls_imagenes.append(img_url)

    if not urls_imagenes:
        return []

    return _descargar_urls(urls_imagenes, carpeta_salida, session)


def _descargar_con_navegador(url, carpeta_salida, max_scrolls=40, espera_scroll=0.6):
    # 40 scrolls / 0.6s de espera me funciono bien en los sitios que probe,
    # si el capitulo es muy largo y corta antes de tiempo subir max_scrolls
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise RuntimeError(
            "Falta playwright. Instalalo con:\n"
            "  pip install playwright\n"
            "  playwright install chromium"
        ) from e

    parsed = urlparse(url)
    origen = f"{parsed.scheme}://{parsed.netloc}"

    urls_imagenes = []
    cookies = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        contexto = browser.new_context(
            user_agent=HEADERS_BASE["User-Agent"],
            viewport={"width": 1280, "height": 1800},
        )
        page = contexto.new_page()
        page.goto(url, wait_until="networkidle", timeout=60000)

        # scroll para que dispare el lazy loading
        altura_anterior = 0
        for _ in range(max_scrolls):
            page.mouse.wheel(0, 3000)
            time.sleep(espera_scroll)
            altura_actual = page.evaluate("document.body.scrollHeight")
            if altura_actual == altura_anterior:
                break
            altura_anterior = altura_actual

        time.sleep(1.5)  # que terminen de cargar las ultimas

        for el in page.query_selector_all("img"):
            img_url = _extraer_url_desde_atributos(
                lambda attr, _el=el: _el.get_attribute(attr)
            )
            if img_url:
                urls_imagenes.append(img_url)

        cookies = {c["name"]: c["value"] for c in contexto.cookies()}
        browser.close()

    # resolver relativas y sacar duplicados sin perder el orden
    vistas = set()
    urls_finales = []
    for u in urls_imagenes:
        u_abs = urljoin(url, u)
        if u_abs.startswith("http") and u_abs not in vistas:
            vistas.add(u_abs)
            urls_finales.append(u_abs)

    if not urls_finales:
        return []

    headers = dict(HEADERS_BASE)
    headers["Referer"] = origen
    session = requests.Session()
    session.headers.update(headers)
    session.cookies.update(cookies)

    return _descargar_urls(urls_finales, carpeta_salida, session)


def descargar_imagenes(url, carpeta_salida="imagenes_webtoon", modo="auto"):
    # modo: "auto" (default) prueba requests y si no hay nada usa js
    #       "requests" solo scraping del html crudo
    #       "js" siempre navegador headless
    if modo in ("auto", "requests"):
        print("Intentando descarga rapida (requests)...")
        rutas = _descargar_con_requests(url, carpeta_salida)
        if rutas:
            print(f"Descarga completa ({len(rutas)} imagenes).")
            return rutas
        if modo == "requests":
            print("No se encontraron imagenes en el html crudo.")
            return []
        print("No se encontraron imagenes con requests, probando con navegador headless...")

    print("Descargando con navegador headless (puede tardar mas)...")
    rutas = _descargar_con_navegador(url, carpeta_salida)
    print(f"Descarga completa ({len(rutas)} imagenes)." if rutas else "No se encontraron imagenes tampoco con el navegador.")
    return rutas
