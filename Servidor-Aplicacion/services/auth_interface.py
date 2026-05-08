import requests
import xml.etree.ElementTree as ET


class AuthInterface:
    def __init__(self, base_url="http://localhost:5002"):
        self.base_url = base_url

    def validar_token(self, token):
        xml = f"""
        <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                        xmlns:tns="multi.soap.service">
            <soapenv:Header/>
            <soapenv:Body>
                <tns:validar_token>
                    <tns:token>{token}</tns:token>
                </tns:validar_token>
            </soapenv:Body>
        </soapenv:Envelope>
        """
        headers = {"Content-Type": "text/xml;charset=UTF-8"}

        try:
            # ← CAMBIAR AQUÍ: /auth/validar_token en lugar de /auth/validar
            r = requests.post(f"{self.base_url}/auth/validar_token", data=xml, headers=headers)
            print("STATUS:", r.status_code)
            print("RESPONSE TEXT:\n", r.text)

            # Parsear el XML SOAP
            root = ET.fromstring(r.text)
            ns = {'soap': 'http://schemas.xmlsoap.org/soap/envelope/',
                'tns': 'multi.soap.service'}

            valido = root.find('.//tns:valido', ns)
            id_usuario = root.find('.//tns:id_usuario', ns)

            self.ultimo_id = id_usuario.text if id_usuario is not None else None

            return valido is not None and valido.text.lower() == "true"

        except Exception as e:
            print(f"[AuthInterface] Error validando token: {e}")
            import traceback
            traceback.print_exc()
            return False

    def obtener_id(self, token=None):
        return getattr(self, "ultimo_id", None)