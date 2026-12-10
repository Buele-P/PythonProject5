import streamlit as st
import pandas as pd
import io

# Configuración de la página
st.set_page_config(page_title="Cálculo de Vigas Simplemente Apoyadas", layout="centered")

st.title("Cálculo de Reacciones en Vigas")
st.markdown("Traducción del modelo de **SMath Studio** a **Python / Streamlit**.")

# ---------------------------------------------------------
# 1. ENTRADA DE DATOS (Equivalente a Datos / importData)
# ---------------------------------------------------------
st.sidebar.header("Configuración y Datos")
tol = st.sidebar.number_input("Tolerancia (tol)", value=0.001, format="%.4f", step=0.0001)

opcion_datos = st.sidebar.radio(
    "Fuente de datos:",
    ("Datos por defecto (SMath)", "Subir archivo vigas.txt / CSV", "Editar tabla manualmente")
)

# Datos por defecto extraídos de tu hoja de SMath Studio
datos_default = pd.DataFrame({
    "tipo": ["LUZ", "PUNTUAL", "DISTRIBUIDA"],
    "magnitud_KN": [15.0, -20.0, -10.0],
    "X_INICIO_m": [0.0, 5.0, 0.0],
    "X_FIN_m": [0.0, 5.0, 15.0]
})

df_datos = datos_default.copy()

if opcion_datos == "Subir archivo vigas.txt / CSV":
    archivo = st.sidebar.file_uploader("Sube tu archivo (separado por comas, tabulaciones o espacios)", type=["txt", "csv"])
    if archivo is not None:
        try:
            # Lee automáticamente separadores comunes (coma, tabulación, punto y coma)
            contenido = archivo.getvalue().decode("utf-8")
            df_datos = pd.read_csv(io.StringIO(contenido), sep=None, engine="python")
        except Exception as e:
            st.error(f"Error al leer el archivo: {e}")

elif opcion_datos == "Editar tabla manualmente":
    st.subheader("Tabla de Entrada de Datos")
    st.info("Puedes agregar, eliminar o modificar filas directamente en la tabla.")
    df_datos = st.data_editor(datos_default, num_rows="dynamic", use_container_width=True)

if opcion_datos != "Editar tabla manualmente":
    st.subheader("Matriz de Datos Cargada")
    st.dataframe(df_datos, use_container_width=True)

# ---------------------------------------------------------
# 2. PROCESAMIENTO Y CÁLCULO DE CARGAS (Bucle for en SMath)
# ---------------------------------------------------------
L = 0.0
Fy_cargas = 0.0
MA_cargas = 0.0

# Iteramos sobre cada fila de Datos (equivalente a for i = 2..nf)
for _, fila in df_datos.iterrows():
    tipo = str(fila["tipo"]).strip().upper()
    mag = float(fila["magnitud_KN"])
    xi = float(fila["X_INICIO_m"])
    xf = float(fila["X_FIN_m"])

    if tipo == "LUZ":
        L = mag
    elif tipo == "PUNTUAL":
        Fy_cargas += mag
        MA_cargas += mag * xi
    elif tipo == "DISTRIBUIDA":
        long_q = xf - xi
        Feq = mag * long_q
        xc = (xi + xf) / 2.0
        Fy_cargas += Feq
        MA_cargas += Feq * xc

# Validación de seguridad para evitar división por cero si falta la fila LUZ
if L <= 0:
    st.error("Error: La longitud de la viga ('LUZ') debe ser mayor a 0.")
    st.stop()

# ---------------------------------------------------------
# 3. CÁLCULO DE REACCIONES EN LOS APOYOS
# ---------------------------------------------------------
R_Ax = 0.0
R_By = -MA_cargas / L
R_Ay = -Fy_cargas - R_By

# ---------------------------------------------------------
# 4. VERIFICACIÓN DE EQUILIBRIO ESTÁTICO
# ---------------------------------------------------------
sum_Fx = R_Ax
sum_Fy = R_Ay + R_By + Fy_cargas
sum_MA = MA_cargas + (R_By * L)

equilibrio_ok = (abs(sum_Fx) <= tol) and (abs(sum_Fy) <= tol) and (abs(sum_MA) <= tol)

if equilibrio_ok:
    validacion = "EQUILIBRIO VERIFICADO (DENTRO DE TOLERANCIA)"
else:
    validacion = "ERROR DE EQUILIBRIO (Fuera de tolerancia)"

# ---------------------------------------------------------
# 5. PRESENTACIÓN DE RESULTADOS (Matriz Res)
# ---------------------------------------------------------
st.divider()
st.subheader("Resultados del Análisis")

col1, col2, col3 = st.columns(3)
col1.metric("Luz de Viga (L)", f"{L:.2f} m")
col2.metric("Σ Fy Cargas", f"{Fy_cargas:.2f} kN")
col3.metric("Σ MA Cargas", f"{MA_cargas:.2f} kN·m")

# Construcción de la matriz Res
df_res = pd.DataFrame({
    "Reacción": ["RAx", "RAy", "RBy"],
    "Valor": [round(R_Ax, 4), round(R_Ay, 4), round(R_By, 4)],
    "Unidad": ["KN", "KN", "KN"]
})

st.table(df_res)

# Mostrar estado de equilibrio
if equilibrio_ok:
    st.success(f"**Estado:** {validacion}")
else:
    st.error(f"**Estado:** {validacion}")

with st.expander("Ver detalles de comprobación de equilibrio"):
    st.write(f"- $\\sum F_x = {sum_Fx:.6f}$ kN")
    st.write(f"- $\\sum F_y = {sum_Fy:.6f}$ kN")
    st.write(f"- $\\sum M_A = {sum_MA:.6f}$ kN·m")