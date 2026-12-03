import argparse
import csv
import json
import math
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

import pruebas_funcionales_menu as pruebas


ROOT = Path(__file__).resolve().parent
INPUT_PATH = ROOT / "resultados_pruebas_funcionales_3x.json"
WEEKS = 8
SEED = 20261201


class FakeStreamlit:
    def __init__(self, tipo):
        self.session_state = pruebas.FakeSessionState()
        self.query_params = {"tipo": str(tipo)}

    def write(self, *args, **kwargs):
        pass

    def subheader(self, *args, **kwargs):
        pass


def load_json(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def parse_json_field(value):
    return json.loads(value) if isinstance(value, str) else value


def extract_food_names(menu):
    names = []
    for meal in menu.values():
        if not isinstance(meal, dict):
            continue
        foods = meal.get("alimentos", [])
        if isinstance(foods, dict):
            names.extend(foods.keys())
        elif isinstance(foods, list):
            for food in foods:
                if isinstance(food, str):
                    names.append(food)
                elif isinstance(food, dict):
                    if "alimento" in food:
                        names.append(food["alimento"])
                    else:
                        names.extend(food.keys())
    return names


def sample_std(values):
    return statistics.stdev(values) if len(values) > 1 else 0.0


def parse_recommended_servings(value):
    if not isinstance(value, str) or "/" not in value:
        return None, None
    numerator, denominator = value.split("/", 1)
    return float(numerator), float(denominator)


def round_metric(value):
    return round(float(value), 4)


def perfiles_modelo(base_foods):
    gustos = {
        nombre: 3
        for nombre, datos in base_foods.items()
        if isinstance(datos, dict)
        and "nutricion_por_100g" in datos
        and datos.get("categoria")
    }
    perfiles = []
    for sexo, nombre, altura, peso in (
        ("Hombre", "Modelo_Hombre", 176, 80),
        ("Mujer", "Modelo_Mujer", 162, 66),
    ):
        edad = 45
        tmb = 10 * peso + 6.25 * altura - 5 * edad + (
            5 if sexo == "Hombre" else -161
        )
        perfiles.append(
            {
                "nombre": nombre,
                "email": f"{nombre.lower()}@test.com",
                "objetivo": "mantener",
                "peso": peso,
                "altura": altura,
                "edad": edad,
                "sexo": sexo,
                "actividad_diaria": "Actividad moderada",
                "tmb": tmb,
                "GETD": tmb * 1.55,
                "alergias": [],
                "gustos": gustos.copy(),
            }
        )
    return perfiles


def main(weeks=WEEKS, tipo=1):
    if weeks < 2:
        raise ValueError("Se necesitan al menos dos semanas para calcular la desviación típica.")
    if tipo not in (0, 1):
        raise ValueError("El parámetro tipo debe ser 0 o 1.")

    suffix = f"{weeks}_semanas_tipo_{tipo}"
    output_json = ROOT / f"estadisticas_alimentos_esperanza_{suffix}.json"
    output_foods_csv = ROOT / f"estadisticas_alimentos_esperanza_{suffix}.csv"
    output_categories_csv = ROOT / f"estadisticas_categorias_{suffix}.csv"
    fake_streamlit = FakeStreamlit(tipo)
    sys.modules["streamlit"] = fake_streamlit
    pruebas.grafo.st = fake_streamlit
    pruebas.menu.st = fake_streamlit
    fake_streamlit.session_state.categorias = load_json(
        pruebas.DATA_DIR / "categorias.json"
    )
    fake_streamlit.session_state.distribucion = load_json(
        pruebas.DATA_DIR / "distribucion.json"
    )

    existing_results = load_json(INPUT_PATH)
    results_by_profile = {}
    for result in existing_results:
        results_by_profile.setdefault(result["perfil"], []).append(result)

    base_foods = load_json(pruebas.DATA_DIR / "alimentos.json")
    profiles = pruebas.perfiles_prueba() + perfiles_modelo(base_foods)
    distributions = load_json(pruebas.DATA_DIR / "distribucion.json")
    all_food_categories = {
        name: details["categoria"]
        for name, details in base_foods.items()
        if isinstance(details, dict)
        and "nutricion_por_100g" in details
        and details.get("categoria")
    }

    profile_results = []
    for profile_index, profile in enumerate(profiles):
        if profile["nombre"].startswith("P"):
            prior_runs = results_by_profile.get(profile["nombre"], [])
            if not prior_runs:
                raise ValueError(f"No hay resultados previos para {profile['nombre']}")

            tastes = parse_json_field(prior_runs[0]["gustos"])
            if not isinstance(tastes, dict):
                raise ValueError(f"El mapa de gustos de {profile['nombre']} no es válido")
            profile["gustos"] = tastes
        else:
            tastes = profile["gustos"]

        eligible = pruebas.normalizar_alimentos(base_foods, profile)
        eligible_foods = {
            name: details
            for name, details in eligible.items()
            if isinstance(details, dict)
            and "nutricion_por_100g" in details
            and details.get("categoria")
        }
        excluded_foods = sorted(set(all_food_categories) - set(eligible_foods))

        weekly_counts = []
        for week in range(1, weeks + 1):
            random.seed(SEED + profile_index * weeks + week)
            result = pruebas.generar_menu_perfil(profile, run_id=week)
            foods_this_week = extract_food_names(parse_json_field(result["menu_json"]))
            unknown_foods = set(foods_this_week) - set(eligible_foods)
            if unknown_foods:
                raise ValueError(
                    f"{profile['nombre']} generó alimentos no disponibles: "
                    f"{sorted(unknown_foods)}"
                )
            weekly_counts.append(Counter(foods_this_week))

        food_names = sorted(eligible_foods)
        food_rows = []
        for food in food_names:
            counts = [week_counts.get(food, 0) for week_counts in weekly_counts]
            mean_per_week = statistics.mean(counts)
            std_per_week = sample_std(counts)
            food_rows.append(
                {
                    "alimento": food,
                    "categoria": eligible_foods[food]["categoria"],
                    "gusto": tastes.get(food, 3),
                    "apariciones_por_semana": counts,
                    "semanas_con_consumo": sum(count > 0 for count in counts),
                    "probabilidad_de_consumo_semanal": round_metric(
                        sum(count > 0 for count in counts) / weeks
                    ),
                    "esperanza_apariciones_por_semana": round_metric(mean_per_week),
                    "desviacion_tipica_apariciones_por_semana": round_metric(std_per_week),
                    f"esperanza_apariciones_en_{weeks}_semanas": round_metric(
                        mean_per_week * weeks
                    ),
                    f"desviacion_tipica_apariciones_en_{weeks}_semanas": round_metric(
                        std_per_week * math.sqrt(weeks)
                    ),
                }
            )

        objective_distribution = distributions.get(profile["objetivo"], {})
        category_rows = []
        category_names = sorted(
            category
            for category in objective_distribution
            if category in set(all_food_categories.values())
        )
        for category in category_names:
            category_counts = [
                sum(
                    count
                    for food, count in week_counts.items()
                    if eligible_foods[food]["categoria"] == category
                )
                for week_counts in weekly_counts
            ]
            recommended, opportunities = parse_recommended_servings(
                objective_distribution[category]
            )
            mean_per_week = statistics.mean(category_counts)
            difference = (
                mean_per_week - recommended if recommended is not None else None
            )
            difference_percent = (
                (difference / recommended) * 100
                if recommended not in (None, 0)
                else None
            )
            category_rows.append(
                {
                    "categoria": category,
                    "alimentos_disponibles_tras_poda": sum(
                        details["categoria"] == category
                        for details in eligible_foods.values()
                    ),
                    "recomendacion_porciones_por_semana": recommended,
                    "huecos_semanales_de_referencia": opportunities,
                    "apariciones_observadas_por_semana": [
                        int(count) for count in category_counts
                    ],
                    "esperanza_apariciones_por_semana": round_metric(mean_per_week),
                    "desviacion_tipica_apariciones_por_semana": round_metric(
                        sample_std(category_counts)
                    ),
                    "diferencia_media_vs_recomendacion": (
                        round_metric(difference) if difference is not None else None
                    ),
                    "diferencia_porcentual_vs_recomendacion": (
                        round_metric(difference_percent)
                        if difference_percent is not None
                        else None
                    ),
                }
            )

        profile_results.append(
            {
                "perfil": profile["nombre"],
                "sexo": profile["sexo"],
                "edad": profile["edad"],
                "altura_cm": profile["altura"],
                "peso_kg": profile["peso"],
                "actividad": profile["actividad_diaria"],
                "objetivo": profile["objetivo"],
                "alergias": profile["alergias"],
                "semanas_simuladas": weeks,
                "gustos_utilizados": tastes,
                "alimentos_excluidos_por_poda": excluded_foods,
                "alimentos": food_rows,
                "categorias": category_rows,
            }
        )
        print(
            f"{profile['nombre']}: {weeks} semanas, "
            f"{len(food_rows)} alimentos disponibles, "
            f"{len(excluded_foods)} excluidos por alergias"
        )

    report = {
        "metodo": {
            "fichero_de_perfiles_y_gustos": INPUT_PATH.name,
            "semanas_generadas_por_perfil": weeks,
            "tipo": tipo,
            "interpretacion_tipo": (
                "0: el gusto no pondera la selección; 1: el gusto sí la pondera."
            ),
            "semilla_aleatoria": SEED,
            "semilla_por_perfil_y_semana": (
                f"{SEED} + índice_del_perfil * {weeks} + número_de_semana; "
                "se mantiene igual entre los dos valores de tipo."
            ),
            "unidad_de_alimento": "apariciones en las comidas del menú semanal",
            "perfiles_modelo": {
                "edad_media_de_referencia": "44,55 años, redondeada a 45",
                "alturas_cm": {"Hombre": 176, "Mujer": 162},
                "pesos_kg_estimados_y_confirmados": {"Hombre": 80, "Mujer": 66},
                "actividad": "Actividad moderada",
                "objetivo": "mantener",
                "alergias": [],
                "gusto_por_alimento": 3,
            },
            "desviacion_tipica_semanal": (
                f"Desviación muestral entre las {weeks} semanas simuladas."
            ),
            "desviacion_tipica_del_horizonte": (
                "Desviación semanal muestral multiplicada por la raíz del número "
                "de semanas; supone semanas independientes."
            ),
            "referencia_categorias": (
                "El numerador de cada fracción en distribucion.json se interpreta "
                "como porciones recomendadas por semana."
            ),
        },
        "perfiles": profile_results,
    }

    output_json.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    expected_total_field = f"esperanza_apariciones_en_{weeks}_semanas"
    std_total_field = f"desviacion_tipica_apariciones_en_{weeks}_semanas"
    food_fields = [
        "perfil",
        "objetivo",
        "alergias",
        "alimento",
        "categoria",
        "gusto",
        "apariciones_por_semana",
        "semanas_con_consumo",
        "probabilidad_de_consumo_semanal",
        "esperanza_apariciones_por_semana",
        "desviacion_tipica_apariciones_por_semana",
        expected_total_field,
        std_total_field,
    ]
    with output_foods_csv.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=food_fields)
        writer.writeheader()
        for profile in profile_results:
            for food in profile["alimentos"]:
                writer.writerow(
                    {
                        "perfil": profile["perfil"],
                        "objetivo": profile["objetivo"],
                        "alergias": ";".join(profile["alergias"]),
                        **{
                            key: json.dumps(value, ensure_ascii=False)
                            if isinstance(value, list)
                            else value
                            for key, value in food.items()
                        },
                    }
                )

    category_fields = [
        "perfil",
        "objetivo",
        "alergias",
        "categoria",
        "alimentos_disponibles_tras_poda",
        "recomendacion_porciones_por_semana",
        "huecos_semanales_de_referencia",
        "apariciones_observadas_por_semana",
        "esperanza_apariciones_por_semana",
        "desviacion_tipica_apariciones_por_semana",
        "diferencia_media_vs_recomendacion",
        "diferencia_porcentual_vs_recomendacion",
    ]
    with output_categories_csv.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=category_fields)
        writer.writeheader()
        for profile in profile_results:
            for category in profile["categorias"]:
                writer.writerow(
                    {
                        "perfil": profile["perfil"],
                        "objetivo": profile["objetivo"],
                        "alergias": ";".join(profile["alergias"]),
                        **{
                            key: json.dumps(value, ensure_ascii=False)
                            if isinstance(value, list)
                            else value
                            for key, value in category.items()
                        },
                    }
                )

    print(f"JSON: {output_json}")
    print(f"CSV alimentos: {output_foods_csv}")
    print(f"CSV categorías: {output_categories_csv}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Estima la frecuencia de consumo por perfil mediante paseos aleatorios."
    )
    parser.add_argument("--weeks", type=int, default=WEEKS)
    parser.add_argument("--tipo", type=int, choices=(0, 1), default=1)
    args = parser.parse_args()
    main(args.weeks, args.tipo)
