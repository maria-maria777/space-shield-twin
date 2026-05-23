import streamlit as st
import matplotlib.pyplot as plt
import numpy as np
import math

# --- TYTUŁ I INTERFEJS CYFROWEGO BLIŹNIAKA ---
st.title("Satellite Launch System: Digital Twin")
st.write("Interaktywny model matematyczny i symulacyjny rakiety nośnej LEO.")

# --- PANEL BOCZNY: PARAMETRY GEOMETRYCZNE I STRUCTURALNE (Modyfikacja wymiarów) ---
st.sidebar.header("Wymiary i Struktura Rakiety")
srednica = st.sidebar.slider("Średnica rakiety (m)", 0.2, 3.0, 1.0, 0.1)
masa_struktury = st.sidebar.slider("Masa struktury / pusta (kg)", 100, 5000, 1200, 50)
masa_paliwa = st.sidebar.slider("Masa paliwa startowa (kg)", 500, 20000, 8000, 100)
masa_satelity = st.sidebar.number_input("Masa satelity / ładunku (kg)", value=150)

st.sidebar.header(" Parametry Silnika (Napęd)")
ciag_silnika = st.sidebar.slider("Ciąg silnika na ziemi (N)", 10000, 300000, 150000, 5000)
czas_pracy = st.sidebar.slider("Czas pracy silnika (s)", 30, 200, 90, 5)

# --- MODEL MATEMATYCZNY I FIZYCZNY LOTU ---
# Stałe planetarne
G = 6.6743e-11
M_ziemi = 5.972e24
R_ziemi = 6371000  # promień Ziemi w metrach

# Warunki początkowe
wysokosc = 0.0
predkosc_pionowa = 0.0
predkosc_pozioma = 0.0
masa_calkowita = masa_struktury + masa_paliwa + masa_satelity
zuzycie_paliwa_sek = masa_paliwa / czas_pracy

# Tablice do zbierania danych na wykresy
t_historia = []
h_historia = []
v_pionowa_historia = []
v_pozioma_historia = []
m_historia = []
g_historia = []
fazy_misji = []

dt = 1  # krok czasowy symulacji (1 sekunda)
czas_max = 1000  # ZWIĘKSZONY CZAS: całkowity czas symulacji misji

# Zmienne statusowe sekwencji misji
separacja_stopnia = False
separacja_ladunku = False

# Główna pętla symulacji lotu
for t in range(0, czas_max, dt):
    if wysokosc < 0:
        break
        
    # 1. Obliczanie zmiennej grawitacji (zależnej od wysokości!)
    g = G * M_ziemi / ((R_ziemi + wysokosc) ** 2)
    
    # 2. Zużycie paliwa i bilans masy
    if t < czas_pracy:
        F_ciagu = ciag_silnika
        masa_calkowita -= zuzycie_paliwa_sek
        status = "Lot aktywny (Silnik działa)"
    else:
        F_ciagu = 0.0
        if not separacja_stopnia:
            # Sekwencja misji: Separacja wypalonego stopnia (odejmujemy część masy struktury)
            masa_calkowita -= (0.7 * masa_struktury) 
            separacja_stopnia = True
        
        if t > czas_pracy + 20 and not separacja_ladunku:
            # Sekwencja misji: Separacja ładunku (satelity)
            separacja_ladunku = True
            
        status = "Lot bezwładny (Silnik wyłączony)"
        
    if separacja_ladunku:
        status = "Separacja ładunku osiągnięta"
        
    # 3. Opór aerodynamiczny (poprawiony kierunek działania siły!)
    gestosc_powietrza = 1.225 * math.exp(-wysokosc / 8500) if wysokosc < 100000 else 0.0
    powierzchnia_czolowa = math.pi * ((srednica / 2) ** 2)
    C_d = 0.3  # podstawowy parametr aerodynamiczny rakiety
    
    kierunek_ruchu = 1 if predkosc_pionowa >= 0 else -1
    F_oporu = kierunek_ruchu * 0.5 * gestosc_powietrza * (predkosc_pionowa ** 2) * C_d * powierzchnia_czolowa
    
    # 4. Przyspieszenie z równania ruchu (F = m * a)
    F_wypadkowa_pionowa = F_ciagu - (masa_calkowita * g) - F_oporu
    a_pionowe = F_wypadkowa_pionowa / masa_calkowita
    
    # Aktualizacja prędkości pionowej i wysokości
    predkosc_pionowa += a_pionowe * dt
    wysokosc += predkosc_pionowa * dt
    
    # Gravity turn (pochylenie trajektorii w bok po 15 sekundach w celu wejścia na orbitę LEO)
    if t > 15 and F_ciagu > 0:
        a_poziome = (F_ciagu * 0.15) / masa_calkowita  # składowa pozioma ciągu
        predkosc_pozioma += a_poziome * dt
    elif t >= czas_pracy:
        # W kosmosie prędkość pozioma utrzymuje się bez oporów
        predkosc_pozioma = predkosc_pozioma
        
    # Zapis danych do wykresów
    t_historia.append(t)
    h_historia.append(max(0.0, wysokosc / 1000))  # konwersja na km
    v_pionowa_historia.append(predkosc_pionowa)
    v_pozioma_historia.append(predkosc_pozioma)
    m_historia.append(masa_calkowita)
    g_historia.append(g)
    fazy_misji.append(status)

# --- DASHBOARD TELEMETRYCZNY (WYNIKI CYFROWEGO BLIŹNIAKA) ---
st.subheader("Panel telemetryczny misji")
max_wysokosc = max(h_historia)
max_predkosc = max([math.sqrt(vp**2 + vk**2) for vp, vk in zip(v_pionowa_historia, v_pozioma_historia)])

col1, col2, col3 = st.columns(3)
col1.metric("Maks. Wysokość (Apogeum)", f"{max_wysokosc:.2f} km")
col2.metric("Maks. Prędkość całkowita", f"{max_predkosc:.0f} m/s")
col3.metric("Końcowa Prędkość Pozioma", f"{v_pozioma_historia[-1]:.0f} m/s")

# Analiza osiągnięcia orbity LEO
st.subheader("Analiza osiągnięcia zadanej orbity")

if max_wysokosc >= 160.0 and v_pozioma_historia[-1] >= 7000:
    st.success("SUKCES: Satelita pomyślnie wprowadzony na niską orbitę okołoziemską (LEO)!")
else:
    st.error("PORAŻKA: Rakieta nie osiągnęła stabilnej orbity. Dostosuj wymiary, masę paliwa lub ciąg silnika!")

# --- WIZUALIZACJA: WYKRESY TRAJEKTORII LOTU ---
st.subheader("Wykresy charakterystyk lotu")

fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10, 12))

# Wykres 1: Wysokość w czasie
ax1.plot(t_historia, h_historia, color='dodgerblue', lw=2)
ax1.set_ylabel("Wysokość (km)")
ax1.set_title("Profil misji: Wysokość w funkcji czasu")
ax1.grid(True, linestyle="--", alpha=0.6)

# Wykres 2: Prędkości (pionowa i pozioma)
ax2.plot(t_historia, v_pionowa_historia, label="Prędkość pionowa (m/s)", color='orange', lw=2)
ax2.plot(t_historia, v_pozioma_historia, label="Prędkość pozioma (m/s)", color='green', lw=2)
ax2.set_ylabel("Prędkość (m/s)")
ax2.set_title("Prędkość rakiety")
ax2.legend()
ax2.grid(True, linestyle="--", alpha=0.6)

# Wykres 3: Zużycie paliwa / masa całkowita
ax3.plot(t_historia, m_historia, color='crimson', lw=2)
ax3.set_xlabel("Czas misji (s)")
ax3.set_ylabel("Masa całkowita układu (kg)")
ax3.set_title("Zużycie paliwa i sekwencja separacji")
ax3.grid(True, linestyle="--", alpha=0.6)

st.pyplot(fig)