from altair import value
import streamlit as st
import formulario
import base64
import json
from pathlib import Path
import matplotlib.pyplot as plt
import grafo
import networkx as nx
import os
import menu
import plato


st.set_page_config(page_title="Math Diet", layout="wide") 
estilos_path = Path(__file__).resolve().parent / "estilos"
css = (estilos_path / "estilos.css").read_text(encoding="utf-8")
fondo_base64 = base64.b64encode((estilos_path / "fondo1.jpg").read_bytes()).decode("ascii")
css = css.replace(
    "url('./estilos/fondo1.jpg')",
    f"url('data:image/jpeg;base64,{fondo_base64}')",
)
st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

alimentos_path_user = Path(__file__).resolve().parent / "datos" / f"alimentos.json"        
alimentos_path_default = Path(__file__).resolve().parent / "datos" / "alimentos.json"

datos_path_user = Path(__file__).resolve().parent / "datos" / f"datosuser.json" 
categorias_path = Path(__file__).resolve().parent / "datos" / f"categorias.json"

with categorias_path.open("r", encoding="utf-8") as f:
                st.session_state.categorias = json.load(f)


if "user" not in st.session_state:
    st.session_state.user = None

if "alimentos" not in st.session_state:
    # Cargamos el fichero JSON relativo a este archivo (repo_root/datos/alimentos.json)
        
    if "user" in st.session_state:
        alimentos_path_user = Path(__file__).resolve().parent / "datos" / f"alimentos_{st.session_state.get('datos', {}).get('email', 'default')}.json"
        try:
            with alimentos_path_user.open("r", encoding="utf-8") as f:
                st.session_state.alimentos_user = json.load(f)
                
        except FileNotFoundError:
            with alimentos_path_default.open("r", encoding="utf-8") as f:
                st.session_state.alimentos = json.load(f)
                st.session_state.alimentos_user = st.session_state.alimentos
                
                
            # Simulación por si aún no creas el archivo
        except Exception as e:
            st.error(f"Error cargando {alimentos_path_default}: {e}")
            st.session_state.alimentos = {
                "251111": {"nombre_bedca": "Huevo de gallina entero", "categoria": "Huevos y derivados", "valoracion_usuario": 4.5},
                "295000": {"nombre_bedca": "Merluza fresca", "categoria": "Pescados y derivados", "valoracion_usuario": 4.0}
            }
    else:
        alimentos_path_user = Path(__file__).resolve().parent / "datos" / f"alimentos.json"        
else:   
    try:
        with alimentos_path_user.open("r", encoding="utf-8") as f:
            st.session_state.alimentos_user = json.load(f)
            
        
        
    except Exception as e:
        st.error(f"Error cargando {alimentos_path_default}: {e}")
        st.session_state.alimentos = {
            "251111": {"nombre_bedca": "Huevo de gallina entero", "categoria": "Huevos y derivados", "valoracion_usuario": 4.5},
            "295000": {"nombre_bedca": "Merluza fresca", "categoria": "Pescados y derivados", "valoracion_usuario": 4.0}
        }
        


st.header("Bienvenido a Math Diet")
st.write("Esta página te va a ayudar a generar un menú personalizado en función de tus necesidades mediante Teoría de Grafos")


preferencias_labels = {
        "FRU": "Alergia a los frutos secos — Evita nueces, almendras y avellanas",
        "CAC": "Alergia a los cacahuetes — No comer cacahuetes ni derivados",
        "LAC": "Intolerancia a la lactosa — Evita leche y lácteos comunes",
        "HUE": "Alergia al huevo — Incluye huevos de gallina y derivados",
        "API": "Alergia al apio — Evita sopas, caldos y salsas con apio",
        "MOL": "Alergia a los moluscos — Incluye mejillones, almejas y ostras",
        "PES": "Alergia al pescado — Evita todo tipo de pescados",
        "CRU": "Alergia a los crustáceos — Incluye camarones y langostas",
        "SOJ": "Alergia a la soja — Evita salsas de soja y productos derivados",
        "MOS": "Alergia a la mostaza — Incluye mostaza y condimentos similares",
        "SES": "Alergia al sésamo — Evita semillas y aceites de sésamo",
        "ALT": "Alergia a los altramuces — Evita legumbres exóticas",
        "SUL": "Alergia al dióxido de azufre y sulfitos — Evita conservantes en bebidas y alimentos",
        "VEG": "Soy vegano — No consumir ningún producto animal",
        "GLU": "Soy celíaco — Evita gluten y derivados de trigo"
    }



if "datos_completados" not in st.session_state:
    st.session_state.datos_completados = False

if "datos" not in st.session_state:
    st.session_state.datos = None

if "preferencias_completadas" not in st.session_state:
    st.session_state.preferencias_completadas = False

if "preferencias" not in st.session_state:
    st.session_state.preferencias = None
    
if "objetivo_completado" not in st.session_state:
    st.session_state.objetivo_completado = False


if "objetivo" not in st.session_state:
    st.session_state.objetivo = None


if "gustos" not in st.session_state:
    st.session_state.gustos = None

if "grafo_base" not in st.session_state:
    st.session_state.grafo_base = None
if "grafo_personalizado" not in st.session_state:
    st.session_state.grafo_personalizado = None


def _guardar_datos_usuario():
    datos_usuario = st.session_state.get("datos")
    
    if not datos_usuario or not datos_usuario.get("email"):
        return
    email = datos_usuario["email"].strip()
    if not email:
        return
    datos_path = Path(__file__).resolve().parent / "datos" / f"datosuser_{email}.json"
    user_data = {
        **datos_usuario,
        "preferencias": st.session_state.get("preferencias"),
        "objetivo": st.session_state.get("objetivo"),
        "gustos": st.session_state.get("gustos"),
    }
    with open(datos_path, "w", encoding="utf-8") as f:
        json.dump(user_data, f, ensure_ascii=False, indent=2) 


tab1, tab2, tab3, tab4 = st.tabs(["Datos Biométricos", "Objetivo Nutricional","Alergias y Restricciones", "Gustos Alimentarios"])

with tab1:
   
    # permitir cargar datos guardados por email
    cargar_email = st.text_input("Cargar datos por email (si ya existen)")
    if st.button("Cargar datos") and cargar_email.strip():
        datos_path = Path(__file__).resolve().parent / "datos" / f"datosuser_{cargar_email.strip()}.json"
        alimentos_path_user = Path(__file__).resolve().parent / "datos" / f"alimentos_{cargar_email.strip()}.json"
        if datos_path.exists():
            with open(datos_path, 'r', encoding='utf-8') as f:
                datos_cargados = json.load(f)
            st.session_state.datos = datos_cargados 
            st.session_state.preferencias = datos_cargados.get('preferencias')
            st.session_state.objetivo = datos_cargados.get('objetivo')
            st.session_state.distribucion = menu.calcular_distribucion_nutricional(st.session_state.objetivo)
            objetivo_combo = st.session_state.objetivo
            if objetivo_combo == "ganar_deportista":
                objetivo_combo = "ganar"
            if objetivo_combo not in ("mantener", "perder", "ganar"):
                objetivo_combo = "mantener"
            st.session_state["objetivo_nutricional"] = objetivo_combo
            st.session_state.gustos = datos_cargados.get('gustos')
            st.session_state.datos_completados = True
            st.session_state.preferencias_completadas = True
            st.session_state.objetivo_completado = True
            st.success(f"✅ Datos cargados para: {cargar_email}")
        else:
            st.error("No se encontró datos guardados con ese email.")
        
        if alimentos_path_user.exists():
            with open(alimentos_path_user, 'r', encoding='utf-8') as f:
              
                st.session_state.alimentos_user = json.load(f)
 
            st.success(f"✅ Fichero de alimentos cargado para: {cargar_email}")
        else:
            st.error("No se encontró el fichero de alimentos.")

    # pasar valores por defecto si ya estaban en sesión
    defaults = st.session_state.get('datos', {})
    datos = formulario.pedirDatosBiometricos(defaults=defaults)
    if datos:
        st.session_state.datos_completados = True
        st.session_state.datos = datos
        st.success("✅ Datos biométricos completados")
        st.markdown(f"IMC: {datos['imc']}")
        st.markdown(f"TMB: {datos['tmb']} calorías/día")
        st.markdown(f"Energía Total: {datos['GETD']} calorías/día")
        st.markdown("¡Gracias por proporcionar tus datos! Ahora puedes pasar a la siguiente sección para ingresar tus preferencias alimentarias.")

        # guardar datos por email para recuperarlos después
        st.session_state.datos = datos
        _guardar_datos_usuario()
    else:
        st.markdown("Por favor, completa el formulario para continuar.")

with tab2:
    if not st.session_state.datos_completados:
        st.error("❌ Debes completar los datos biométricos primero")
    st.markdown("Aquí podrás establecer tu objetivo nutricional y recibir un menú personalizado basado en tus datos biométricos y preferencias alimentarias. ¡Próximamente!")
    defaults_obj = st.session_state.get('objetivo')
    objetivo_form = formulario.pedirObjetivoNutricional(defaults_obj)
    objetivo_visible = objetivo_form or st.session_state.get('objetivo')
   # st.markdown(f"Objetivo seleccionado: {objetivo_visible if objetivo_visible else 'No establecido'}")

    if objetivo_form:
        st.session_state.objetivo_completado = True
        st.session_state.objetivo = objetivo_form
        if st.session_state.datos is not None:
            st.session_state.datos["objetivo"] = objetivo_form
        st.session_state.distribucion = menu.calcular_distribucion_nutricional(objetivo_form)
        st.success("✅ Objetivo nutricional completado")
        plato.dibujar_plato(objetivo_form)
        _guardar_datos_usuario()
            

       

with tab3:
    if not st.session_state.objetivo_completado:
        st.error("❌ Debes completar el objetivo antes de continuar")
    preferencias = formulario.pedirPreferenciasAlimentarias(preferencias_labels, defaults=st.session_state.get('preferencias', {}))
    if preferencias:
        st.session_state.preferencias_completadas = True
        st.session_state.preferencias = preferencias
        st.success("✅ Preferencias alimentarias completadas")
        
        _guardar_datos_usuario()
     
    else:
        st.markdown("Completa el formulario de alergias y restricciones alimentarias para ver los resultados.")
    

with tab4:
    if not st.session_state.preferencias_completadas:
        st.error("❌ Debes completar las alergias y restricciones alimentarias primero")
            
    st.markdown("Aquí podrás calificar tus gustos alimentarios para mejorar las recomendaciones de tu menú personalizado. ¡Próximamente!")
    defaults_gustos = st.session_state.get('gustos', {})
    gustos = formulario.pedirGustos(st.session_state.alimentos_user, defaults=defaults_gustos)
    if gustos:
        st.session_state.gustos = gustos
        st.success("✅ Gustos alimentarios completados")
        #Quitar el print para la versión final, lo dejo para que se vea cómo queda el objeto en el Backend
        #st.write("Gustos alimentarios registrados:", gustos)
        _guardar_datos_usuario()
    # Botón para procesar o guardar los datos en el archivo
    st.divider()
    if st.session_state.datos_completados and st.session_state.preferencias_completadas and st.session_state.objetivo_completado:
        if st.button("Guardar y Actualizar Grafo", type="primary"):
            with open(Path(__file__).resolve().parent / "datos" / f"alimentos_{st.session_state.datos['email']}.json", "w", encoding="utf-8") as f:
                json.dump(st.session_state.alimentos_user, f, ensure_ascii=False, indent=2)
                #st.session_state.alimentos = json.load(f)
                st.markdown(f"✅ Guardado el fichero de alimentos: alimentos_{st.session_state.datos['email']}.json")

            st.success("¡Objeto 'alimentos' actualizado y guardado con éxito!")

  
        fig = grafo.pintarGrafo()
        if fig is not None:
            st.pyplot(fig, use_container_width=True)
        
        else:
            st.warning('No se pudo generar el grafo. Revisa el archivo de adyacencia.')
    
        #fig2 = grafo.pintarGrafo('m_adyacencia.csv',st.session_state.alimentos_user, st.session_state.datos['nombre'])
        grafo_personalizado = grafo.podarGrafo(st.session_state.grafo, st.session_state.alimentos_user, st.session_state.get("datos"))
        st.session_state.grafo_personalizado = grafo_personalizado
        fig2 = grafo.dibujar_grafo(grafo_personalizado, st.session_state.alimentos_user,3) #El valor 3 nos permite aumentar el grosor de las aristas para que se vea mejor en la representación del grafo

        if fig2 is not None:
            st.pyplot(fig2, use_container_width=True)
            menu_aleatorio=grafo.generar_menu_aleatorio(grafo_personalizado, nodo_final="USARIO")
            #st.write("Cantidades de alimentos:")
            tabla_menu = menu.calcular_cantidades_alimentos(
                menu_aleatorio,
                st.session_state.alimentos_user,
                st.session_state.datos,
                st.session_state.categorias,
            )
            st.table(tabla_menu)
        else:
            st.warning('No se pudo generar el grafo. Revisa el archivo de adyacencia.')


    
   