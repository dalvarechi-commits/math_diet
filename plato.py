import base64
import math
from pathlib import Path

import streamlit as st
import plotly.graph_objects as go

def dibujar_plato(objetivo):
    datos = st.session_state.get("datos")
    if not isinstance(datos, dict) or not datos:
        st.error("⚠️ Antes de dibujar el plato, completa el formulario de datos biometricos.")
        return

    st.caption("Ajustado según los principios de la International Society of Sports Nutrition (ISSN) y Harvard.")

   
    sexo = datos.get("sexo", "Mujer")
    edad = datos.get("edad", 25)
    peso = datos.get("peso", 60.0)
    altura = datos.get("altura", 165)

    actividad = datos.get("actividad_diaria", "Sedentario (Poco o nada de ejercicio)")

   # objetivo = st.session_state.datos.get("objetivo", "Mantener Peso")

 
    GETD = datos.get("GETD", 2400)  # Valor por defecto si no se encuentra
    #st.write(f"Objetivo Nutricional en plato: {objetivo} y actividad diaria: {actividad}")

    # Lógica de Distribución Corregida
    if objetivo == "ganar":
        calorias = GETD * 1.10
        # Carbohidratos altos (35%) para glucógeno/fuerza + Proteína alta (30%)
        # Frutas y Verduras reducidas al 35% para no saciar en exceso
        secciones = {
            "Verduras y hortalizas ": 25,
            "Fuentes de Proteína": 30,
            "Fuentes de Carbohidratos": 35,           
            "Frutas y derivados": 10
        }
        g_prot_kg = 1.8
    elif objetivo == "ganar_deportista":
            calorias = GETD * 1.10
            # Carbohidratos altos (35%) para glucógeno/fuerza + Proteína alta (30%)
            # Frutas y Verduras reducidas al 35% para no saciar en exceso
            secciones = {
                "Verduras y hortalizas": 25,
                "Fuentes de Proteína": 30,
                "Fuentes de Carbohidratos": 35,
                "Frutas y derivados": 10
            }
            g_prot_kg = 1.8
    elif objetivo == "perder":
        calorias = GETD * 0.80
        # Verduras + Frutas al 50% para saciedad + Proteína alta (30%) para proteger masa magra
        secciones = {
            "Verduras y hortalizas": 40,
            "Fuentes de Proteína": 30,
            "Fuentes de Carbohidratos": 20,
            "Frutas y derivados": 10
        }
        g_prot_kg = 1.4
    else:  # Mantener Peso
        calorias = GETD
        # Plato Harvard estándar (50% Frutas/Verduras, 25% Proteína, 25% Carbohidratos)
        secciones = {
            "Verduras y hortalizas": 35,
            "Fuentes de Proteína": 25,
            "Fuentes de Carbohidratos": 25,
            "Frutas y derivados": 15
        }
        g_prot_kg = 0.8
    datos["calorias"] = calorias
    gramos_proteina = peso * g_prot_kg
    datos["gramos_proteina"] = gramos_proteina
    colores = ["#9CD8B5", "#DA9B9B", "#F5F1BF", "#D1B1F5FF"]
    ruta_estilos = Path(__file__).resolve().parent / "estilos"
    iconos_alimentos = [
        base64.b64encode((ruta_estilos / nombre).read_bytes()).decode("ascii")
        for nombre in ("verduras.svg", "proteinas.svg", "hidratos.svg", "frutas.svg")
    ]
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("Metas Energéticas y de Macronutrientes")
        st.metric("Gasto Calórico Estimado (GETD)", f"{round(GETD)} kcal")
        st.metric("Calorías Diarias Objetivo", f"{round(calorias)} kcal", delta=f"{round(calorias - GETD)} kcal")
        
        st.subheader("Ingesta Proteica Recomendada")
        st.metric("Proteína Diaria", f"{round(gramos_proteina)} g", delta=f"{g_prot_kg} g/kg peso")


    with col2:
        st.subheader("Distribución del Plato")
        
        fig = go.Figure()

        # Borde exterior simulando vajilla de loza
        fig.add_shape(
            type="circle",
            xref="x", yref="y",
            x0=-1.1, y0=-1.1, x1=1.1, y1=1.1,
            line=dict(color="#BDC3C7", width=14),
            fillcolor="#FAF9F6", 
            layer="below"
        
        )

        # Borde interior del plato
        fig.add_shape(
            type="circle",
            xref="x", yref="y",
            x0=-0.98, y0=-0.98, x1=0.98, y1=0.98,
            line=dict(color="#D0D3D4", width=2), 
            layer="below"
        )

        # Graficar sectores
        
        fig.add_trace(go.Pie(
            labels=list(secciones.keys()),
            values=list(secciones.values()),
            marker=dict(colors=colores, line=dict(color='#FFFFFF', width=3)),
            textinfo='none',
            hoverinfo='label+percent',
            hole=0.0,
            domain=dict(x=[0.15, 0.85], y=[0.15, 0.85]),
            rotation=0,
            direction='clockwise',
            sort=False
        ))

        total = sum(secciones.values())
        radio_plato = (0.85 - 0.15) * 1.2
        angulo_inicio = 90
        for valor, icono in zip(secciones.values(), iconos_alimentos):
            amplitud = valor / total * 360
            angulo_medio = math.radians(angulo_inicio - amplitud / 2)

            for radio, es_icono in ((0.70, True), (0.35, False)):
                x = radio_plato * radio * math.cos(angulo_medio)
                y = radio_plato * radio * math.sin(angulo_medio)
                if es_icono:
                    fig.add_layout_image(
                        source="data:image/svg+xml;base64," + icono,
                        xref="x",
                        yref="y",
                        x=x,
                        y=y,
                        sizex=0.36,
                        sizey=0.36,
                        xanchor="center",
                        yanchor="middle",
                        layer="above",
                    )
                else:
                    fig.add_annotation(
                        x=x,
                        y=y,
                        xref="x",
                        yref="y",
                        text=f"{valor / total:.0%}",
                        showarrow=False,
                        font=dict(size=14, color="#263238"),
                    )
            angulo_inicio -= amplitud

        fig.update_layout(
            showlegend=True,
            legend=dict(orientation="h", yanchor="bottom", y=-0.1, xanchor="center", x=0.5),
            margin=dict(t=20, b=20, l=20, r=20),
            height=500,
            width=500,
            font=dict(size=14, color="#263238"),
            dragmode=False,
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)', 
            xaxis=dict(range=[-1.2, 1.2], visible=False, fixedrange=True),
            yaxis=dict(range=[-1.2, 1.2], visible=False, fixedrange=True, scaleanchor="x", scaleratio=1)
        )

        st.plotly_chart(fig, use_container_width=True)

