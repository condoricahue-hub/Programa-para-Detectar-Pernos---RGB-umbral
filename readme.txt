DETECCION Y CLASIFICACION DE OBJETOS POR TAMANO - VISION ARTIFICIAL
=====================================================================
Examen final - Laboratorio de Automatizacion
Procesamiento Digital de Imagenes Aplicado a la Ingenieria Industrial UNJFSC

QUE HACE EL PROGRAMA
---------------------
Aplicacion web (Streamlit) de vision artificial que detecta, clasifica por
tamano y cuenta objetos en una foto. El caso de uso de este examen es el
conteo automatico de pernos de una linea de produccion metalmecanica, pero
la logica de deteccion (detection_ops.py) no depende de que sean pernos:
sirve para cualquier objeto que se pueda separar del fondo con un umbral.

1. Procesamiento digital de imagenes
   Convierte la imagen a escala de grises y aplica umbralizacion, mostrando
   las 4 vistas: original, escala de grises, umbralizada y objetos
   detectados (estos ultimos con el recuadro coloreado segun su categoria
   de tamano: verde = corto, ambar = mediano, rojo = largo).

2. Deteccion de objetos
   Detecta automaticamente cada objeto (region conectada) y calcula su ID,
   area, ancho y alto en pixeles. Antes de contar, aplica un cierre
   morfologico que une fragmentos internos (por ejemplo, las franjas que
   deja la rosca de un perno tras binarizar) para que cada pieza se cuente
   como un solo objeto y no como decenas de pedazos sueltos.

3. Clasificacion
   Clasifica cada objeto por longitud en corto / mediano / largo. El
   umbral automatico busca los 2 saltos de tamano mas grandes entre las
   longitudes detectadas (en vez de repartir por tercios de cantidad),
   para que objetos de tamano casi identico no queden separados en
   categorias distintas. Tambien se pueden fijar los limites a mano.

4. Calibracion opcional
   Si se indica cuantos pixeles equivalen a 1 cm, tambien muestra la
   longitud de cada objeto en centimetros ademas de pixeles.

5. Supabase
   Guarda el conteo por tamano de cada imagen procesada en la tabla
   conteo_pernos (id, fecha, imagen, tamano, cantidad), e incluye un
   historial de lo guardado.

6. Interfaz "consola industrial"
   En vez de una barra lateral, los parametros se organizan como pestanas
   (Procesamiento / Clasificacion / Calibracion) dentro de un panel de
   control dentro del area principal. Diseno oscuro tipo HMI de planta:
   tipografia monoespaciada, paneles con esquinas tipo retina, medidor
   segmentado para la clasificacion y tarjetas de indicadores (KPI).


ESTRUCTURA DEL PROYECTO
------------------------
- app.py               Interfaz Streamlit: panel de control por pestanas,
                        carga de imagen y visualizacion de resultados.
- detection_ops.py      Logica pura de deteccion/clasificacion (NumPy /
                        SciPy / Pillow), independiente de Streamlit. Se
                        puede importar y probar sin abrir la app.
- db.py                 Conexion a Supabase (lee credenciales de .env o de
                        los Secrets de Streamlit Cloud).
- sql/create_table.sql  Sentencia para crear la tabla conteo_pernos.
- sql/rls_options.sql   Dos opciones para el acceso (Row Level Security);
                        hay que elegir y ejecutar UNA de las dos a mano.
- tests/test_detection_ops.py
                        Pruebas automatizadas (pytest) de detection_ops.py.
- PERNOS/               Las 10 imagenes reales entregadas para el examen
                        (imagen01.jpg ... imagen10.jpg).
- .streamlit/config.toml
                        Tema de colores de la interfaz.
- requirements.txt      Dependencias para ejecutar la app.
- requirements-dev.txt  Dependencias + pytest.
- .env.example          Plantilla de variables de entorno (copiar a .env).


REQUISITOS
----------
- Python 3.9 o superior.
- Una cuenta y proyecto de Supabase (gratis en supabase.com).


INSTALACION
------------
1. Crear un entorno virtual (opcional pero recomendado):
       python -m venv venv
       venv\Scripts\activate        (Windows)
       source venv/bin/activate     (macOS/Linux)

2. Instalar las dependencias:
       pip install -r requirements.txt

3. Crear el proyecto en Supabase y, en el SQL Editor, ejecutar en orden:
       sql/create_table.sql
       UNA de las dos opciones de sql/rls_options.sql

4. Configurar las credenciales:
       copiar .env.example como .env
       completar SUPABASE_URL y SUPABASE_KEY (Project Settings -> API,
       usar la "anon public key", NO la "service_role key")


EJECUCION
---------
Desde la carpeta del proyecto:
    streamlit run app.py

Se abrira en el navegador. Desde ahi:
1. En el panel de control (pestanas PROCESAMIENTO / CLASIFICACION /
   CALIBRACION), ajustar el umbral y el resto de parametros si hace falta.
2. Cargar una imagen con objetos (por ejemplo, alguna de PERNOS/).
3. Revisar la tabla de deteccion y la clasificacion por tamano.
4. Click en "Registrar lote en Supabase" para guardar el resultado.


PRUEBAS AUTOMATIZADAS
----------------------
    pip install -r requirements-dev.txt
    pytest tests/

23 pruebas: deteccion de objetos, cierre morfologico, clasificacion por
saltos naturales, calibracion a centimetros, y color de los recuadros por
categoria.


PUBLICACION (Streamlit Community Cloud)
-----------------------------------------
1. Subir este proyecto a un repositorio de GitHub (sin el archivo .env,
   ya esta en .gitignore).
2. Entrar a share.streamlit.io, conectar el repositorio y seleccionar
   app.py como archivo principal.
3. En "Advanced settings -> Secrets", pegar:
       SUPABASE_URL = "https://TU-PROYECTO.supabase.co"
       SUPABASE_KEY = "TU_ANON_PUBLIC_KEY"
4. Deploy. La URL publica es la que se entrega junto con el acceso a las
   tablas de Supabase, segun piden las observaciones del examen.


NOTAS TECNICAS
---------------
- La deteccion de regiones usa conectividad de 8 vecinos y una sola pasada
  sobre la imagen (np.bincount + scipy.ndimage.find_objects).
- Si la app detecta muchos mas "objetos" de los que hay en realidad, casi
  siempre es porque la rosca del perno quedo fragmentada en varias franjas
  al binarizar. Subir el valor de "Cierre morfologico (px)" (pestana
  Procesamiento -> Ajustes avanzados) suele resolverlo; si en cambio se
  fusionan objetos distintos que estan muy cerca entre si, hay que bajarlo.
- Los umbrales de clasificacion (corto/mediano/largo) se calculan por
  defecto buscando los 2 saltos de tamano mas grandes entre las longitudes
  detectadas en la propia imagen (no por tercios de cantidad), para agrupar
  juntos a los objetos de tamano similar. Se pueden fijar a mano desde la
  pestana Clasificacion si se prefiere un criterio fijo en pixeles (o en
  cm, si se calibra).
- Probado con las 10 imagenes reales del examen (carpeta PERNOS/): con
  umbral 191 y cierre morfologico 9px, imagen01.jpg detecta correctamente
  los 12 pernos presentes (6 cortos, 4 medianos, 2 largos).
