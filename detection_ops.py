"""Funciones puras de procesamiento y deteccion de objetos (pernos).

Separadas de app.py (Streamlit) para poder probarlas con pytest sin
necesidad de levantar ninguna interfaz.
"""

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

LUMINANCE_WEIGHTS = (0.299, 0.587, 0.114)


def to_grayscale(image_array):
    """Convierte una imagen RGB a un array 2D de luminancia (escala de grises)."""
    if image_array.ndim == 3:
        return np.dot(image_array[..., :3], LUMINANCE_WEIGHTS).astype(np.uint8)
    return image_array


def to_grayscale_rgb(image_array):
    """Convierte a escala de grises manteniendo 3 canales (para mostrar en pantalla)."""
    gray = to_grayscale(image_array)
    return np.stack((gray, gray, gray), axis=-1)


def apply_threshold(image_array, threshold, invert=True):
    """Devuelve una mascara binaria 0/1 donde 1 = objeto (perno).

    invert=True (por defecto): el fondo es claro y los pernos son mas oscuros,
    por lo que un pixel es "objeto" si su luminancia es MENOR al umbral.
    invert=False: el objeto es mas claro que el fondo (>= umbral).
    """
    gray = to_grayscale(image_array)
    if invert:
        return (gray < threshold).astype(np.uint8)
    return (gray >= threshold).astype(np.uint8)


def threshold_to_rgb(mask):
    """Convierte una mascara 0/1 a una imagen RGB blanco/negro para mostrarla."""
    binary = (mask.astype(np.uint8)) * 255
    return np.stack((binary, binary, binary), axis=-1)


def close_gaps(mask, kernel_size=7):
    """Cierra pequeños huecos y lineas delgadas dentro de la mascara binaria.

    Objetos con textura (por ejemplo la rosca de un perno) quedan, tras el
    umbral, como franjas separadas por lineas oscuras finas: cada franja se
    detectaria como un objeto distinto. El cierre morfologico (dilatar y
    luego erosionar con el mismo kernel) rellena esos huecos delgados sin
    cambiar el tamaño exterior del objeto, para que vuelva a ser una sola
    region conectada. Si kernel_size <= 1, no hace nada.
    """
    if kernel_size <= 1:
        return mask
    structure = np.ones((kernel_size, kernel_size), dtype=bool)
    closed = ndimage.binary_closing(mask.astype(bool), structure=structure)
    return closed.astype(np.uint8)


def detect_objects(mask, min_area=20):
    """Etiqueta regiones conectadas (8-vecindad) sobre la mascara binaria.

    Devuelve (labeled_array, objects) donde objects es una lista de dicts con:
    id, area (px^2), width, height (px), length_px (el mayor de width/height),
    bbox (row_min, col_min, row_max, col_max) y centroid (row, col).

    Usa np.bincount + ndimage.find_objects (una sola pasada sobre la imagen)
    en vez de recorrerla una vez por cada region, para que sea rapido incluso
    en imagenes de alta resolucion o con muchos objetos.
    """
    labeled, num_features = ndimage.label(mask, structure=np.ones((3, 3)))
    if num_features == 0:
        return labeled, []

    areas = np.bincount(labeled.ravel(), minlength=num_features + 1)
    bboxes = ndimage.find_objects(labeled)

    objects = []
    next_id = 1
    for label_id, bbox in enumerate(bboxes, start=1):
        if bbox is None:
            continue
        area = int(areas[label_id])
        if area < min_area:
            continue
        row_slice, col_slice = bbox
        height = int(row_slice.stop - row_slice.start)
        width = int(col_slice.stop - col_slice.start)
        objects.append({
            "id": next_id,
            "label": label_id,
            "area": area,
            "width": width,
            "height": height,
            "length_px": max(width, height),
            "bbox": (int(row_slice.start), int(col_slice.start),
                     int(row_slice.stop), int(col_slice.stop)),
            "centroid": (row_slice.start + height / 2, col_slice.start + width / 2),
        })
        next_id += 1

    return labeled, objects


def auto_length_thresholds(objects):
    """Calcula automaticamente los umbrales corto/mediano buscando los 2
    saltos de tamaño mas grandes entre las longitudes detectadas (ordenadas),
    en vez de repartir por tercios de CANTIDAD.

    Repartir por tercios de cantidad puede separar en categorias distintas a
    objetos casi identicos (ej. 288 px vs 291 px) solo por estar justo en el
    borde de un tercio. Buscar los cortes naturales agrupa juntos a los
    objetos de tamaño similar y solo separa donde realmente hay una
    diferencia de tamaño notoria.
    """
    if not objects:
        return 0, 0
    lengths = sorted(o["length_px"] for o in objects)
    n = len(lengths)
    if n < 3:
        return lengths[0], lengths[-1]

    gaps = [(lengths[i + 1] - lengths[i], i) for i in range(n - 1)]
    gaps.sort(key=lambda g: (-g[0], g[1]))
    cut_indexes = sorted(idx for _, idx in gaps[:2])
    short_max = lengths[cut_indexes[0]]
    medium_max = lengths[cut_indexes[1]]
    return short_max, medium_max


def classify_by_length(objects, short_max, medium_max):
    """Asigna a cada objeto su categoria: 'corto', 'mediano' o 'largo'."""
    for obj in objects:
        length = obj["length_px"]
        if length <= short_max:
            obj["tamano"] = "corto"
        elif length <= medium_max:
            obj["tamano"] = "mediano"
        else:
            obj["tamano"] = "largo"
    return objects


def count_by_size(objects):
    """Cuenta cuantos objetos hay de cada tamano."""
    counts = {"corto": 0, "mediano": 0, "largo": 0}
    for obj in objects:
        counts[obj.get("tamano", "corto")] += 1
    return counts


def px_to_cm(length_px, px_per_cm):
    """Convierte una longitud en pixeles a centimetros, dada una calibracion
    (cuantos pixeles equivalen a 1 cm). Devuelve None si no hay calibracion."""
    if not px_per_cm:
        return None
    return round(length_px / px_per_cm, 2)


SIZE_COLORS = {
    "corto": (22, 163, 74),      # verde
    "mediano": (217, 119, 6),    # ambar
    "largo": (220, 38, 38),      # rojo
}


def draw_bounding_boxes(image_array, objects, box_color=(255, 0, 0),
                         text_color=(255, 255, 255), width=3, size_colors=None):
    """Dibuja un rectangulo y el ID de cada objeto sobre una copia de la imagen.

    Si el objeto ya tiene la clave 'tamano' (ver classify_by_length), el
    recuadro se colorea segun su categoria (verde/ambar/rojo) en vez de usar
    box_color para todos; asi la imagen anotada muestra de un vistazo la
    clasificacion, no solo la deteccion.
    """
    img = Image.fromarray(image_array.astype(np.uint8)).convert("RGB")
    draw = ImageDraw.Draw(img)
    colors = size_colors if size_colors is not None else SIZE_COLORS
    for obj in objects:
        row_min, col_min, row_max, col_max = obj["bbox"]
        color = colors.get(obj.get("tamano"), box_color)
        draw.rectangle([col_min, row_min, col_max, row_max], outline=color, width=width)
        label_y = max(0, row_min - 16)
        draw.rectangle([col_min, label_y, col_min + 18, label_y + 14], fill=color)
        draw.text((col_min + 3, label_y), str(obj["id"]), fill=text_color)
    return np.array(img)
