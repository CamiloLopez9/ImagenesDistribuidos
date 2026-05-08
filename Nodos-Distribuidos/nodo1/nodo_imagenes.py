import Pyro5.api
from PIL import Image, ImageOps, ImageFilter, ImageEnhance, ImageDraw, ImageFont
import io
import socket
import base64
import uuid

import os
import psycopg2
from psycopg2 import sql
import time
import signal
import sys
import requests
from dotenv import load_dotenv
import urllib.parse  # ← Agregar esta importación
from pathlib import Path


# =========================================================
# 🔹 FUNCIÓN PARA OBTENER LA IMAGEN LOCAL O DESCARGARLA
# =========================================================
load_dotenv()

# 📂 Ruta base configurable
BASE_LOCAL = os.getenv("IMAGES_PATH", "./imagenes")

def obtener_imagen_local(ruta: str) -> str:
    """Convierte una ruta o URL en una ruta local válida."""
    try:
        # 1️⃣ Si ya existe localmente
        if os.path.exists(ruta):
            print(f"[DEBUG] Imagen encontrada localmente: {ruta}")
            return ruta

        # 2️⃣ Si es URL → descargar
        if ruta.startswith("http://") or ruta.startswith("https://"):
            # ✅ CODIFICAR LA URL CORRECTAMENTE
            parsed_url = urllib.parse.urlparse(ruta)
            encoded_path = urllib.parse.quote(parsed_url.path, safe='/')
            encoded_url = parsed_url._replace(path=encoded_path).geturl()
            
            nombre = os.path.basename(parsed_url.path)
            os.makedirs(BASE_LOCAL, exist_ok=True)
            ruta_local = os.path.join(BASE_LOCAL, nombre)
            print(f"[DEBUG] Descargando imagen desde {encoded_url} a {ruta_local}...")
            
            r = requests.get(encoded_url)
            if r.status_code == 200:
                with open(ruta_local, "wb") as f:
                    f.write(r.content)
                print(f"[DEBUG] Imagen descargada correctamente.")
                return ruta_local
            else:
                raise FileNotFoundError(f"No se pudo descargar la imagen desde {encoded_url} (status {r.status_code})")
        
        # 3️⃣ Si es relativo tipo "/imagenes/foto1.jpg"
        elif ruta.startswith("/imagenes/"):
            nombre = os.path.basename(ruta)
            ruta_local = os.path.join(BASE_LOCAL, nombre)
            print(f"[DEBUG] Reconstruida ruta local: {ruta_local}")
            if not os.path.exists(ruta_local):
                raise FileNotFoundError(f"La imagen no existe en la ruta local: {ruta_local}")
            return ruta_local
        
        # 4️⃣ Si nada aplica
        else:
            raise FileNotFoundError(f"Ruta inválida: {ruta}")
            
    except Exception as e:
        print(f"[ERROR obtener_imagen_local] {e}")
        raise



# =========================================================
# 🔹 CLASE PRINCIPAL DEL NODO
# =========================================================
@Pyro5.api.expose
class ImageProcessor:

    def procesar_lote(self, imagen_dict):
        """Procesa una imagen aplicando una lista de transformaciones y sube el resultado a BD-IMAGES"""
        ruta = imagen_dict["ruta"]
        print(f"[INFO] Procesando imagen desde: {ruta}")

        # 🔹 Usa la función obtener_imagen_local
        ruta_local = obtener_imagen_local(ruta)

        # Cargar la imagen (ya sea descargada o local)
        image_b64 = self._load_image_from_path(ruta_local)

        # Aplicar transformaciones
        for trans in imagen_dict["transformaciones"]:
            nombre = trans["nombre"]
            params = trans.get("parametros", {})

            if nombre == "grises":
                image_b64 = self.convertir_a_grises(image_b64)
            elif nombre == "rotar":
                image_b64 = self.rotar(image_b64, params.get("angulo", 90))
            elif nombre == "redimensionar":
                image_b64 = self.redimensionar(image_b64, params.get("ancho", 100), params.get("alto", 100))
            elif nombre == "recortar":
                image_b64 = self.recortar(image_b64, params.get("x1", 0), params.get("y1", 0),
                                          params.get("x2", 50), params.get("y2", 50))
            elif nombre == "reflejar":
                image_b64 = self.reflejar(image_b64, params.get("horizontal", True))
            elif nombre == "desenfocar":
                image_b64 = self.desenfocar(image_b64, params.get("radio", 2))
            elif nombre == "perfilar":
                image_b64 = self.perfilar(image_b64)
            elif nombre == "ajustar_brillo_contraste":
                image_b64 = self.ajustar_brillo_contraste(image_b64,
                                                          params.get("brillo", 1.0),
                                                          params.get("contraste", 1.0))
            elif nombre == "insertar_texto":
                image_b64 = self.insertar_texto(image_b64,
                                                params.get("texto", "Demo"),
                                                params.get("x", 10),
                                                params.get("y", 10),
                                                params.get("tamano", 20),
                                                tuple(params.get("color", (255, 255, 255))))
            elif nombre == "convertir_formato":
                image_b64 = self.convertir_formato(image_b64, params.get("formato", "PNG"))

        # ✅ ENVIAR EL ARCHIVO AL SERVIDOR DE IMÁGENES (BD-IMAGES)
        from io import BytesIO

        # Obtener id_imagen e id_nodo del diccionario recibido
        id_imagen = imagen_dict.get("id_imagen", 0)
        id_nodo = imagen_dict.get("id_nodo", 0)

        # Generar un nombre único para el archivo
        nombre_archivo = f"resultado_{id_imagen}_{id_nodo}.png"

        # Convertir el base64 a bytes
        file_bytes = base64.b64decode(image_b64)

        # URL del endpoint de subida en BD-IMAGES
        url_upload = "http://localhost:5003/resultados/upload"

        # Preparar los datos del formulario
        files = {
            'file': (nombre_archivo, BytesIO(file_bytes), 'image/png')
        }
        data = {
            'id_imagen': id_imagen,
            'id_nodo': id_nodo,
            'formato': 'png'
        }

        try:
            print(f"[INFO] Enviando resultado al servidor de imágenes: {url_upload}")
            response = requests.post(url_upload, files=files, data=data, timeout=30)
            response.raise_for_status()
            result = response.json()

            # ✅ Devolver el base64, la URL pública y el formato
            url_publica = result['ruta_resultado']
            print(f"[INFO] Resultado registrado en BD-IMAGES: {url_publica}")
            return image_b64, url_publica, "PNG"

        except Exception as e:
            print(f"[ERROR] No se pudo enviar el resultado al servidor de imágenes: {e}")
            raise Exception(f"Error al enviar resultado a BD-IMAGES: {str(e)}")

    # =========================================================
    # 🔹 Transformaciones individuales
    # =========================================================
    def convertir_a_grises(self, image_b64):
        img = self._b64_to_image(image_b64).convert("L")
        return self._image_to_b64(img)

    def redimensionar(self, image_b64, ancho, alto):
        img = self._b64_to_image(image_b64).resize((ancho, alto))
        return self._image_to_b64(img)

    def recortar(self, image_b64, x1, y1, x2, y2):
        img = self._b64_to_image(image_b64).crop((x1, y1, x2, y2))
        return self._image_to_b64(img)

    def rotar(self, image_b64, grados):
        img = self._b64_to_image(image_b64).rotate(grados, expand=True)
        return self._image_to_b64(img)

    def reflejar(self, image_b64, horizontal=True):
        img = self._b64_to_image(image_b64)
        img = ImageOps.mirror(img) if horizontal else ImageOps.flip(img)
        return self._image_to_b64(img)

    def desenfocar(self, image_b64, radio=2):
        img = self._b64_to_image(image_b64).filter(ImageFilter.GaussianBlur(radio))
        return self._image_to_b64(img)

    def perfilar(self, image_b64):
        img = self._b64_to_image(image_b64).filter(ImageFilter.SHARPEN)
        return self._image_to_b64(img)

    def ajustar_brillo_contraste(self, image_b64, brillo=1.0, contraste=1.0):
        img = self._b64_to_image(image_b64)
        img = ImageEnhance.Brightness(img).enhance(brillo)
        img = ImageEnhance.Contrast(img).enhance(contraste)
        return self._image_to_b64(img)

    def insertar_texto(self, image_b64, texto, x, y, tamano=20, color=(255, 255, 255)):
        img = self._b64_to_image(image_b64)
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("arial.ttf", tamano)
        except:
            font = ImageFont.load_default()
        draw.text((x, y), texto, fill=color, font=font)
        return self._image_to_b64(img)

    def convertir_formato(self, image_b64, formato="PNG"):
        img = self._b64_to_image(image_b64)
        return self._image_to_b64(img, formato=formato.upper())

    # =========================================================
    # 🔹 Utilidades internas
    # =========================================================
    def _b64_to_image(self, image_b64):
        return Image.open(io.BytesIO(base64.b64decode(image_b64)))

    def _image_to_b64(self, img, formato="PNG"):
        output = io.BytesIO()
        img.save(output, format=formato)
        return base64.b64encode(output.getvalue()).decode("utf-8")

    def _load_image_from_path(self, ruta):
        with open(ruta, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")


# =========================================================
# 🔹 FUNCIÓN PARA ACTUALIZAR ESTADO DEL NODO EN BD (NO TOCAR)
# =========================================================
def actualizar_estado_bd(nombre_nodo, ip, estado):
    """Actualiza el estado y la IP del nodo en la base de datos"""
    try:
        conn = psycopg2.connect(
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "ortizrios1"),
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432"),
            database=os.getenv("DB_NAME", "BancoDeImagenes")
        )
        cur = conn.cursor()
        query = sql.SQL("""
            UPDATE nodo
            SET direccion_ip = %s, estado = %s
            WHERE nombre = %s
        """)
        cur.execute(query, (ip, estado, nombre_nodo))
        conn.commit()
        cur.close()
        conn.close()
        print(f"[DB] Nodo '{nombre_nodo}' marcado como {estado} ({ip}) ✅")
    except Exception as e:
        print(f"[ERROR DB] No se pudo actualizar la tabla nodo: {e}")



# =========================================================
# 🔹 MAIN DEL NODO
# =========================================================
if __name__ == "__main__":
    nombre_nodo = "nodo1"

    try:
        ip_local = socket.gethostbyname(socket.gethostname())
        print(f"[INFO] IP local detectada: {ip_local}")

        # Conexión al NameServer
        print("[INFO] Conectando al NameServer...")
        ns = Pyro5.api.locate_ns(host="localhost", port=9090)

        # Crear el daemon del nodo
        daemon = Pyro5.api.Daemon(host=ip_local)
        uri = daemon.register(ImageProcessor())

        # Registrar el nodo en Pyro
        ns.register(nombre_nodo, uri)
        print(f"[INFO] Nodo '{nombre_nodo}' registrado en Pyro: {uri}")

        # Actualizar en la BD como activo
        actualizar_estado_bd(nombre_nodo, ip_local, "activo")

        # Manejar señal de salida (Ctrl+C o cierre)
        def cerrar_nodo(sig, frame):
            print("\n[INFO] Cerrando nodo...")
            actualizar_estado_bd(nombre_nodo, ip_local, "inactivo")
            sys.exit(0)

        signal.signal(signal.SIGINT, cerrar_nodo)
        signal.signal(signal.SIGTERM, cerrar_nodo)

        print("[INFO] Esperando solicitudes Pyro...")
        daemon.requestLoop()

    except Exception as e:
        print(f"[ERROR] No se pudo iniciar el nodo: {e}")
        time.sleep(2)
