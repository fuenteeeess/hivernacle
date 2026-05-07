"""" *********************************  ESP32 WEB 2LEDs ********************************
      Programa que permite el control de salidas digitales desde una página web local
      WIFI configuarada como AP (modo punto de acceso)

    Encarna García                                                    Marzo 2026
************************************************************************************"""
from machine import Pin
import network # La libreria network permite realitzar la connexión WiFi
import socket # La libreria socket permite crear el Web server utilitzando sockets y el Python socket API.


# -------- CONFIGURACIÓN WIFI EN MODO PUNTO DE ACCESO (AP) ----------

ap_if = network.WLAN(network.AP_IF)   # Creamos el objeto que controla la interfaz AP
ap_if.active(True)                    # Activamos el modo Punto de Acceso

# Configuración de los parámetros del AP
ap_if.config(
    essid="DESKTOP-1KPEIO5 2321",         # Nombre de la red WiFi
    password="12345678",                 # Sin contraseña (authmode=0 → red abierta)
    authmode=0,                  # 0 = red abierta
    max_clients=4,               # Número máximo de clientes simultáneos
    channel=1,                   # Canal WiFi recomendado (1, 6 u 11)
    hidden=False                 # Red visible
)

# Mostramos información por el terminal
print("\n--- Informació del Punt d'Accés ---")
print("IP asignada:", ap_if.ifconfig())

# -----Definimos los GPIOs de conexión de los LEDS -----------------------------
rojo = Pin(2, Pin.OUT)
verde = Pin(41, Pin.OUT)

# -----------Función que permite programar la página web en html ---------------------
# El código HTML va dentro de la función web_page()
#Esta función genera dinámicamente el código HTML dependiendo del estado actual de los LEDs.

def web_page():
  # Comprobamos el estado actual de los LEDs
  if rojo.value() == 1:
    estado_ROJO="Encendido" 
  else:
    estado_ROJO="Apagado"
    
  if verde.value() == 1:
    estado_VERDE="Encendido" 
  else:
    estado_VERDE="Apagado"
  
  html = """<html>

    <head>
        <title> ESP32 LED Web Server </title>
        <meta name="viewport" content="width=device-width, initial-scale=1">        

<!-- En la etiqueta style definimos estilo. CSS -->
        <style>
            html{
                font-family: Helvetica;
                display:inline-block;
                margin: 0px auto;
                text-align: center;
            }
        
            h1{
                color: #0F3376;
                padding: 2vh;
                }
            
            p{
            font-size: 1.5rem;
            }
        
            .button{
                display: inline-block;
                background-color: #EC7063;
                border: none;
                border-radius: 4px;
                color: white;
                padding: 16px 40px;
                text-decoration: none;
                font-size: 30px;
                margin: 2px;
                cursor: pointer;
            }
        
           .button_OFF{
               background-color: #4286f4;
            }
            
            .button_verde{
               background-color: #2EF527;
            }
        
        </style>
    
    </head>
  
    <body>
        <h1> Control encendido LED </h1>

<!-- Para cada LED es necesario poner 2 textos (p) para indicar estado y dos enlaces que al clicar el botón envien un mensaje (verde_ON...)-->
        
    <!-- Estado de los LEDS -->
        
        <p>Estado del LED rojo: <strong>""" + estado_ROJO + """</strong> </p>
        <p>Estado del LED verde: <strong>""" + estado_VERDE + """</strong> </p>
    
    <!-- Enlaces control LED rojo -->    
        
        <p>
            <a href="/rojo_on">
            <button class="button"> ACTIVAR </button>
            </a>
        </p>
        
        
      <!-- Enlaces control LED verde -->    
        
        <p>
            <a href="/verde_on">
            <button class="button button_verde"> ACTIVAR </button>
            </a>
        </p>
        
      <!-- Enlaces control APAGADO --> 
        <p> <a href="/off">
            <button class="button button_OFF">DESACTIVAR</button>
            </a>
        </p>
        
       
    </body>

</html>"""
  return html

# -------- CONFIGURACIÓN DEL SERVIDOR WEB ----------

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)   # Creamos el socket TCP
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1) # Permite reutilizar el puerto 80
s.bind(('', 80))                                        # Enlazamos el servidor al puerto 80
s.listen(5)                                             # Permitimos hasta 5 conexiones en cola

print("🌐 Servidor HTTP activo en el puerto 80")


# -------- BUCLE PRINCIPAL DEL SERVIDOR ----------

while True:
    try:
        # Esperamos a que un cliente se conecte
        client, addr = s.accept()
        print("Conexión desde:", addr)

        # Leemos la petición HTTP del navegador
        request = client.recv(1024).decode()
        path = request.split(' ')[1]   # Extraemos la ruta solicitada
        print("Petición:", path)

        # -------- CONTROL DE RUTAS --------
        # Si el usuario pulsa ACTIVAR rojo
        if path == "/rojo_on":
            rojo.on()   # Encendemos el LED
        
        elif path == "/verde_on":
            verde.on()

        # Si el usuario pulsa DESACTIVAR
        elif path == "/off":
            rojo.off()  # Apagamos el LED
            verde.off()

        # Generamos la página actualizada
        response = web_page()

        # -------- ENVÍO DE RESPUESTA HTTP --------
        # Enviamos cabeceras HTTP correctas
        client.send("HTTP/1.1 200 OK\r\n")
        client.send("Content-Type: text/html\r\n")
        client.send("Connection: close\r\n\r\n")

        # Enviamos el contenido HTML
        client.sendall(response)

        # Cerramos la conexión con el cliente
        client.close()

    except Exception as e:
        # En caso de error lo mostramos por el terminal
        print("Error en la conexión:", e)



