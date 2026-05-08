import json
import os
import base64
import requests
from nodo.nodo_manager import NodoManager
from services.db_interface import DBInterface
from services.auth_interface import AuthInterface


class Coordinador:
    def __init__(self):
        self.nodo_manager = NodoManager()
        self.db = DBInterface()
        self.auth = AuthInterface()

    def procesar_solicitud(self, usuario_token, lote_imagenes):
        print("=" * 60)
        print("COORDINADOR: procesar_solicitud llamado")
        print(f"Token: {usuario_token}")
        print(f"Lote type: {type(lote_imagenes)}")
        print(f"Lote content: {lote_imagenes}")
        print("=" * 60)

        try:
            # 1️⃣ Validar usuario
            print("COORDINADOR: Paso 1 - Validando token...")
            if not self.auth.validar_token(usuario_token):
                return {"error": "Usuario no autenticado"}
            print("COORDINADOR: Token válido")

            print("COORDINADOR: Paso 2 - Obteniendo ID usuario...")
            id_usuario = self.auth.obtener_id(usuario_token)
            print(f"COORDINADOR: ID usuario obtenido: {id_usuario}")

            # 2️⃣ Registrar solicitud
            print("COORDINADOR: Paso 3 - Creando solicitud...")
            id_solicitud = self.db.crear_solicitud(id_usuario)
            print(f"COORDINADOR: Solicitud creada: {id_solicitud}")

            resultados = []

            for idx, imagen in enumerate(lote_imagenes):
                print(f"COORDINADOR: Procesando imagen {idx}: {imagen['nombre']}")

                # 3️⃣ Construir URL
                nombre_escaped = requests.utils.requote_uri(imagen["nombre"])
                imagen_url = f"{self.db.base_url.rstrip('/')}/imagenes/{nombre_escaped}"
                print(f"COORDINADOR: URL construida para descarga: {imagen_url}")

                # 4️⃣ Registrar imagen
                id_imagen = self.db.registrar_imagen(id_solicitud, imagen["nombre"], imagen_url)
                print(f"COORDINADOR: Imagen registrada: {id_imagen}")

                # 5️⃣ Registrar transformaciones
                for i, trans in enumerate(imagen["transformaciones"]):
                    print(f"   → Transformación {i}: {trans['nombre']}")
                    parametros = trans.get("parametros", {})
                    if isinstance(parametros, dict):
                        parametros = json.dumps(parametros)
                    self.db.registrar_transformacion(id_imagen, trans["nombre"], parametros)
                print("COORDINADOR: Transformaciones registradas")

                # 6️⃣ Seleccionar nodo
                nodo = self.nodo_manager.seleccionar_nodo()
                if not nodo:
                    print("⚠️ No hay nodos disponibles")
                    self.db.registrar_log(id_solicitud, None, "No hay nodos disponibles")
                    continue

                try:
                    # Crear una copia del diccionario de la imagen
                    imagen_para_nodo = dict(imagen)
                    # Agregar la URL de descarga
                    imagen_para_nodo["url"] = imagen_url
                    # ✅ Añadir los IDs necesarios para el nodo
                    imagen_para_nodo["id_imagen"] = id_imagen
                    imagen_para_nodo["id_nodo"] = nodo.id

                    print(f"COORDINADOR: Enviando imagen al nodo {nodo.nombre} → {imagen_para_nodo['url']}")
                    resultado = nodo.proxy.procesar_lote(imagen_para_nodo)
                    print(f"COORDINADOR: Resultado recibido del nodo: {resultado}")

                    # 7️⃣ Validar respuesta del nodo
                    ruta_resultado = None
                    formato = None
                    base64_data = None

                    if isinstance(resultado, dict):
                        ruta_resultado = resultado.get("ruta_resultado")
                        formato = resultado.get("formato")
                        base64_data = resultado.get("resultado_base64")

                    elif isinstance(resultado, tuple):
                        # Si el nodo devuelve una tupla tipo (base64, ruta, formato)
                        print("⚠️ Nodo devolvió tupla, adaptando formato de respuesta...")
                        if len(resultado) == 3:
                            base64_data, ruta_resultado, formato = resultado
                        elif len(resultado) == 2:
                            base64_data, ruta_resultado = resultado
                        else:
                            print("⚠️ Tupla inesperada devuelta por el nodo:", resultado)
                    else:
                        print("⚠️ Tipo de resultado desconocido:", type(resultado))

                    # El nodo ya devolvió la URL pública en ruta_resultado
                    # No hay necesidad de guardar localmente
                    pass
                    # Registrar resultado
                    self._registrar_resultado_en_db(id_imagen, nodo.id, ruta_resultado, formato)

                    self.db.registrar_log(
                        id_solicitud,
                        nodo.id,
                        f"Imagen {imagen['nombre']} procesada en {nodo.nombre}"
                    )

                    resultados.append({
                        "imagen": imagen["nombre"],
                        "ruta": ruta_resultado,  # ✅ Esta es la URL pública que el frontend puede usar.
                        "formato": formato
                    })

                except Exception as e:
                    print(f"❌ COORDINADOR: Error al llamar nodo: {e}")
                    import traceback; traceback.print_exc()
                    self.db.registrar_log(id_solicitud, nodo.id, f"Error procesando {imagen['nombre']}: {str(e)}")

            # 8️⃣ Finalizar solicitud
            print("COORDINADOR: Finalizando solicitud...")
            self.db.actualizar_estado_solicitud(id_solicitud, "finalizada")

            return {"id_solicitud": id_solicitud, "resultados": resultados}

        except Exception as e:
            print(f"❌ COORDINADOR: EXCEPCIÓN CAPTURADA: {e}")
            import traceback; traceback.print_exc()
            return {"error": str(e)}

    # -------------------------------------------------------
    # MÉTODOS AUXILIARES
    # -------------------------------------------------------



    def _registrar_resultado_en_db(self, id_imagen, id_nodo, ruta_resultado, formato):
        """
        Envía el resultado al servicio DB-Images (/resultados).
        """
        url_db = f"{self.db.base_url.rstrip('/')}/resultados"
        payload = {
            "id_imagen": id_imagen,
            "id_nodo": id_nodo,
            "ruta_resultado": ruta_resultado,
            "formato": formato
        }

        try:
            resp = requests.post(url_db, json=payload, headers={"Content-Type": "application/json"})
            print(f"📤 Enviando resultado a DB: {payload}")
            print(f"📥 DB respondió: {resp.status_code} {resp.text}")
            resp.raise_for_status()
        except Exception as e:
            print(f"❌ Error al registrar resultado en DB: {e}")