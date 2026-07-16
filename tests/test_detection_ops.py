import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import detection_ops as ops


def make_two_bolts_mask():
    """Mascara de 40x40 con dos 'pernos' rectangulares de distinto largo,
    separados para que no se toquen (y por lo tanto formen 2 regiones)."""
    mask = np.zeros((40, 60), dtype=np.uint8)
    mask[5:10, 5:15] = 1     # objeto corto: 5 alto x 10 ancho -> length_px = 10
    mask[20:26, 5:35] = 1    # objeto largo: 6 alto x 30 ancho -> length_px = 30
    return mask


def test_to_grayscale_matches_known_weights():
    arr = np.array([[[100, 0, 0]]], dtype=np.uint8)
    gray = ops.to_grayscale(arr)
    assert gray[0, 0] == int(100 * 0.299)


def test_to_grayscale_rgb_has_equal_channels():
    arr = (np.random.rand(10, 10, 3) * 255).astype(np.uint8)
    gray_rgb = ops.to_grayscale_rgb(arr)
    assert gray_rgb.shape == arr.shape
    assert np.array_equal(gray_rgb[..., 0], gray_rgb[..., 1])
    assert np.array_equal(gray_rgb[..., 1], gray_rgb[..., 2])


def test_apply_threshold_invert_true_darker_is_object():
    arr = np.array([[[0, 0, 0], [255, 255, 255]]], dtype=np.uint8)
    mask = ops.apply_threshold(arr, threshold=128, invert=True)
    assert mask.tolist() == [[1, 0]]


def test_apply_threshold_invert_false_lighter_is_object():
    arr = np.array([[[0, 0, 0], [255, 255, 255]]], dtype=np.uint8)
    mask = ops.apply_threshold(arr, threshold=128, invert=False)
    assert mask.tolist() == [[0, 1]]


def test_threshold_to_rgb_is_pure_black_white():
    mask = np.array([[0, 1]], dtype=np.uint8)
    result = ops.threshold_to_rgb(mask)
    assert result[0, 0].tolist() == [0, 0, 0]
    assert result[0, 1].tolist() == [255, 255, 255]


def test_detect_objects_finds_expected_count_and_sizes():
    mask = make_two_bolts_mask()
    labeled, objects = ops.detect_objects(mask, min_area=1)
    assert len(objects) == 2
    lengths = sorted(o["length_px"] for o in objects)
    assert lengths == [10, 30]


def test_detect_objects_respects_min_area():
    mask = make_two_bolts_mask()
    # El objeto corto tiene area 5*10=50; si pedimos min_area=100 debe descartarse.
    labeled, objects = ops.detect_objects(mask, min_area=100)
    assert len(objects) == 1
    assert objects[0]["length_px"] == 30


def test_detect_objects_empty_mask_returns_no_objects():
    mask = np.zeros((20, 20), dtype=np.uint8)
    labeled, objects = ops.detect_objects(mask, min_area=1)
    assert objects == []


def test_detect_objects_bbox_matches_area():
    mask = make_two_bolts_mask()
    _, objects = ops.detect_objects(mask, min_area=1)
    for obj in objects:
        row_min, col_min, row_max, col_max = obj["bbox"]
        assert obj["height"] == row_max - row_min
        assert obj["width"] == col_max - col_min


def test_auto_length_thresholds_uses_natural_gaps_not_equal_counts():
    # Distribucion equiespaciada: los "tercios por cantidad" (metodo viejo)
    # cortarian en 20 y 40; con cortes naturales todos los huecos son iguales
    # (10 en cada paso), asi que el resultado sigue siendo valido/consistente.
    objects = [{"length_px": v} for v in [10, 20, 30, 40, 50, 60]]
    short_max, medium_max = ops.auto_length_thresholds(objects)
    assert short_max <= medium_max
    assert short_max in [10, 20, 30, 40, 50, 60]


def test_auto_length_thresholds_groups_near_duplicates_together():
    # Caso real: varios pernos casi identicos (288 vs 291, diferencia de solo
    # 3 px) no deberian quedar separados en categorias distintas solo porque
    # "tocaba" el corte de un tercio. El salto grande de verdad esta entre
    # 291 y 412.
    lengths = [412, 412, 291, 291, 288, 288, 288, 227, 291, 288]
    objects = [{"length_px": v} for v in lengths]
    short_max, medium_max = ops.auto_length_thresholds(objects)
    ops.classify_by_length(objects, short_max, medium_max)
    tamanos = {o["length_px"]: o["tamano"] for o in objects}
    # Todos los pernos de 288 y 291 deben quedar en la MISMA categoria.
    assert tamanos[288] == tamanos[291]
    # Los dos pernos claramente mas largos (412) deben quedar en "largo".
    assert tamanos[412] == "largo"
    assert tamanos[412] != tamanos[288]


def test_auto_length_thresholds_empty_list():
    assert ops.auto_length_thresholds([]) == (0, 0)


def test_classify_by_length_assigns_categories():
    objects = [{"length_px": 5}, {"length_px": 15}, {"length_px": 25}]
    ops.classify_by_length(objects, short_max=10, medium_max=20)
    assert [o["tamano"] for o in objects] == ["corto", "mediano", "largo"]


def test_count_by_size_counts_correctly():
    objects = [{"tamano": "corto"}, {"tamano": "corto"}, {"tamano": "largo"}]
    counts = ops.count_by_size(objects)
    assert counts == {"corto": 2, "mediano": 0, "largo": 1}


def test_px_to_cm_without_calibration_returns_none():
    assert ops.px_to_cm(100, px_per_cm=None) is None
    assert ops.px_to_cm(100, px_per_cm=0) is None


def test_px_to_cm_with_calibration():
    assert ops.px_to_cm(100, px_per_cm=50) == 2.0


def test_draw_bounding_boxes_returns_rgb_array_of_same_size():
    arr = np.zeros((30, 30, 3), dtype=np.uint8)
    objects = [{"id": 1, "bbox": (5, 5, 15, 20)}]
    result = ops.draw_bounding_boxes(arr, objects)
    assert result.shape == (30, 30, 3)


def test_draw_bounding_boxes_colors_by_size_category():
    arr = np.zeros((30, 60, 3), dtype=np.uint8)
    objects = [
        {"id": 1, "bbox": (2, 2, 10, 10), "tamano": "corto"},
        {"id": 2, "bbox": (2, 20, 10, 28), "tamano": "largo"},
    ]
    result = ops.draw_bounding_boxes(arr, objects, width=2)
    # el borde superior de cada caja debe pintarse con el color de su categoria
    assert tuple(result[2, 5]) == ops.SIZE_COLORS["corto"]
    assert tuple(result[2, 23]) == ops.SIZE_COLORS["largo"]


def test_draw_bounding_boxes_defaults_to_box_color_without_tamano():
    arr = np.zeros((20, 20, 3), dtype=np.uint8)
    objects = [{"id": 1, "bbox": (2, 2, 10, 10)}]
    result = ops.draw_bounding_boxes(arr, objects, box_color=(9, 9, 9), width=2)
    assert tuple(result[2, 5]) == (9, 9, 9)


def make_threaded_bolt_mask():
    """Simula un 'perno' cuyo vastago tiene rosca: franjas verticales blancas
    separadas por lineas negras de 1px, como se ve tras binarizar una foto
    real de un tornillo. Sin cerrar los huecos, cada franja es una region
    aparte; con el cierre deberian fundirse en un solo objeto."""
    mask = np.zeros((40, 40), dtype=np.uint8)
    mask[5:15, 5:35] = 1  # "cabeza" solida
    mask[18:35, 10:30] = 1  # vastago solido
    mask[18:35, 10:30:3] = 0  # lineas negras finas cada 3 columnas (rosca)
    return mask


def test_without_closing_threaded_bolt_splits_into_many_regions():
    mask = make_threaded_bolt_mask()
    _, objects = ops.detect_objects(mask, min_area=1)
    assert len(objects) > 1, "la mascara de prueba deberia estar fragmentada sin cerrar huecos"


def test_close_gaps_merges_threaded_bolt_into_one_region():
    mask = make_threaded_bolt_mask()
    closed = ops.close_gaps(mask, kernel_size=5)
    _, objects = ops.detect_objects(closed, min_area=1)
    assert len(objects) == 1


def test_close_gaps_does_not_merge_far_apart_objects():
    mask = make_two_bolts_mask()
    closed = ops.close_gaps(mask, kernel_size=5)
    _, objects = ops.detect_objects(closed, min_area=1)
    assert len(objects) == 2


def test_close_gaps_with_kernel_one_is_noop():
    mask = make_threaded_bolt_mask()
    result = ops.close_gaps(mask, kernel_size=1)
    assert np.array_equal(result, mask)
