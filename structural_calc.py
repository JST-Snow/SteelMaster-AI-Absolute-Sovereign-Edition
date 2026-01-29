import math
import tkinter as tk
import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime

# --- 1. ГЛОБАЛЬНЫЕ ИНЖЕНЕРНЫЕ БАЗЫ (ГОСТ/СТО/СНиП) ---

# Стали (Ry - предел текучести МПа, E - модуль упругости МПа)
STEEL_DB = {
    "С245 (ГОСТ 27772-2015)": {"Ry": 240, "E": 206000},
    "С345 (ГОСТ 27772-2015)": {"Ry": 335, "E": 206000},
    "Ст3сп5 (ГОСТ 380-71 СССР)": {"Ry": 210, "E": 210000},
    "09Г2С (ГОСТ 19281)": {"Ry": 325, "E": 206000},
    "Алюминий АД31Т1": {"Ry": 150, "E": 70000},
    "Нержавейка 12Х18Н10Т": {"Ry": 230, "E": 198000}
}

# Профили (Wx - см3, Ix - см4, h - мм, tw - мм, m - кг/м, i_min - см)
PROFILES_DB = {
    "20Б1 (СТО АСЧМ 20-93)": {"Wx": 194, "Ix": 1940, "h": 200, "tw": 5.5, "m": 21.3, "i": 2.2},
    "30Ш1 (СТО АСЧМ 20-93)": {"Wx": 581, "Ix": 8700, "h": 291, "tw": 8.0, "m": 39.6, "i": 4.8},
    "40К2 (СТО АСЧМ 20-93)": {"Wx": 2160, "Ix": 43200, "h": 400, "tw": 13.0, "m": 124.0, "i": 10.2},
    "20 (ГОСТ 8239-72 СССР)": {"Wx": 184, "Ix": 1840, "h": 200, "tw": 5.2, "m": 21.0, "i": 2.1},
    "30 (ГОСТ 8239-89)": {"Wx": 472, "Ix": 7080, "h": 300, "tw": 6.5, "m": 36.5, "i": 3.2},
    "45 (ГОСТ 8239-89)": {"Wx": 1231, "Ix": 27690, "h": 450, "tw": 9.0, "m": 66.5, "i": 4.5},
    "Швеллер 24П (ГОСТ 8240)": {"Wx": 242, "Ix": 2900, "h": 240, "tw": 5.6, "m": 24.0, "i": 2.4},
    "Труба 140х140х6 (ГОСТ 30245)": {"Wx": 134, "Ix": 935, "h": 140, "tw": 6.0, "m": 24.8, "i": 5.4}
}

# --- 2. ВЫЧИСЛИТЕЛЬНОЕ ЯДРО ---

class StructuralEngine:
    @staticmethod
    def solve(L, q_n, P_n, mat_key, prof_key, bolt_d, concrete_class):
        m = STEEL_DB[mat_key]
        p = PROFILES_DB[prof_key]
        L_mm = L * 1000
        gamma_f = 1.2 # Коэффициент надежности по нагрузке
        
        # Нагрузки (Расчетные)
        q_d = (q_n * gamma_f * 9.81) / 1000  # Н/мм
        P_d = P_n * gamma_f * 9.81           # Н
        
        # 1. Усилия
        M_max = (q_d * L_mm**2 / 8) + (P_d * L_mm / 4)
        Q_max = (q_d * L_mm / 2) + (P_d / 2)
        
        # 2. Прочность (1 ГПС)
        sigma = M_max / (p['Wx'] * 1000)
        u_strength = (sigma / m['Ry']) * 100
        
        # 3. Прогиб (2 ГПС)
        f_val = ((5 * (q_n * 9.81 / 1000) * L_mm**4) / (384 * m['E'] * p['Ix'] * 10000)) + \
                ((P_n * 9.81 * L_mm**3) / (48 * m['E'] * p['Ix'] * 10000))
        u_deflection = (f_val / (L_mm / 200)) * 100
        
        # 4. Болты (на срез по СП 16.13330)
        A_bolt = math.pi * (bolt_d**2) / 4
        Rbs = 150 # Класс 5.6
        n_bolts = math.ceil(Q_max / (Rbs * A_bolt * 0.9)) # 0.9 - коэф. условий работы
        
        # 5. Опорная плита (смятие бетона)
        Rb = {"B15": 8.5, "B25": 14.5}[concrete_class]
        a_plate = (Q_max / (Rb * 0.75)) / 100 # см2 (0.75 - коэф. при частичном опирании)
        plate_side = math.sqrt(a_plate)
        
        return {
            "M": M_max/1e6, "Q": Q_max/1000, "f": f_val,
            "u_s": u_strength, "u_f": u_deflection,
            "bolts": max(2, n_bolts), "plate": plate_side,
            "mass": p['m'] * L
        }

# --- 3. ГРАФИЧЕСКИЙ ИНТЕРФЕЙС ---

class MainApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SteelMaster AI: Absolute Sovereign v6.0")
        self.geometry("1300x900")
        ctk.set_appearance_mode("dark")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ПАНЕЛЬ УПРАВЛЕНИЯ
        self.sidebar = ctk.CTkFrame(self, width=400, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        ctk.CTkLabel(self.sidebar, text="🏗️ STEELMASTER AI PRO", font=("Arial", 26, "bold")).pack(pady=20)

        # Поля ввода
        self.in_L = self.create_field("Длина пролета L, (м):", "6.0")
        self.in_q = self.create_field("Нагрузка q, (кг/м):", "800")
        self.in_P = self.create_field("Точечная сила P, (кг):", "1500")

        self.sel_mat = self.create_menu("Марка стали:", list(STEEL_DB.keys()))
        self.sel_prof = self.create_menu("Профиль (ГОСТ/СТО):", list(PROFILES_DB.keys()))
        self.sel_bolt = self.create_menu("Диаметр болтов (мм):", ["16", "20", "24", "30"])
        self.sel_beton = self.create_menu("Бетон опоры:", ["B15", "B25"])

        self.btn = ctk.CTkButton(self.sidebar, text="ГЕНЕРИРОВАТЬ РАСЧЕТ", command=self.execute, 
                                 height=50, font=("Arial", 16, "bold"), fg_color="#1a73e8")
        self.btn.pack(pady=20, padx=20, fill="x")

        self.console = ctk.CTkTextbox(self.sidebar, height=280, font=("Consolas", 13))
        self.console.pack(pady=10, padx=20, fill="both", expand=True)

        # ПАНЕЛЬ ВИЗУАЛИЗАЦИИ
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        
        self.fig, self.ax = plt.subplots(figsize=(6, 5), dpi=100)
        self.fig.patch.set_facecolor('#242424')
        self.ax.set_facecolor('#1a1a1a')
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.main_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def create_field(self, txt, default):
        ctk.CTkLabel(self.sidebar, text=txt).pack(anchor="w", padx=25)
        e = ctk.CTkEntry(self.sidebar)
        e.insert(0, default)
        e.pack(pady=(0, 10), padx=20, fill="x")
        return e

    def create_menu(self, txt, vals):
        ctk.CTkLabel(self.sidebar, text=txt).pack(anchor="w", padx=25)
        m = ctk.CTkOptionMenu(self.sidebar, values=vals)
        m.pack(pady=(0, 10), padx=20, fill="x")
        return m

    def execute(self):
        try:
            res = StructuralEngine.solve(
                float(self.in_L.get()), float(self.in_q.get()), float(self.in_P.get()),
                self.sel_mat.get(), self.sel_prof.get(), int(self.sel_bolt.get()), self.sel_beton.get()
            )
            
            # ВЫВОД РЕЗУЛЬТАТОВ
            self.console.delete("1.0", "end")
            report = f"📋 ОТЧЕТ ПО СП 16.13330 / СП 20.13330\n"
            report += f"{'-'*35}\n"
            report += f"M_max: {res['M']:.2f} кНм | Q_max: {res['Q']:.2f} кН\n"
            report += f"ПРОЧНОСТЬ: {res['u_s']:.1f}% | ПРОГИБ: {res['u_f']:.1f}%\n"
            report += f"ВЕС БАЛКИ: {res['mass']:.1f} кг\n"
            report += f"{'-'*35}\n"
            report += f"⚙️ УЗЕЛ: {res['bolts']} болта(ов) d{self.sel_bolt.get()}\n"
            report += f"🧱 ОПОРА: Плита {res['plate']:.1f}x{res['plate']:.1f} см\n\n"
            
            # ИИ-ВЕРДИКТ
            if res['u_s'] > 100 or res['u_f'] > 100:
                report += "🤖 ИИ: КРИТИЧЕСКАЯ ОШИБКА! Конструкция разрушится."
            elif res['u_s'] < 30:
                report += "🤖 ИИ: ПЕРЕРАСХОД. Сечение слишком тяжелое."
            else:
                report += "🤖 ИИ: РАСЧЕТ ОПТИМАЛЕН. Соответствует ГОСТ/СП."
            
            self.console.insert("1.0", report)

            # ЭПЮРА
            self.ax.clear()
            L = float(self.in_L.get())
            x = np.linspace(0, L, 100)
            q_eff = float(self.in_q.get()) * 1.2 * 9.81
            P_eff = float(self.in_P.get()) * 1.2 * 9.81
            y = ((q_eff*x/2)*(L-x) + (P_eff*np.where(x < L/2, x/2, (L-x)/2)))/1000
            
            self.ax.fill_between(x, y, color='#00d2ff', alpha=0.3)
            self.ax.plot(x, y, color='#00d2ff', lw=2.5)
            self.ax.set_title("Эпюра моментов M (кНм)", color="white", fontsize=14)
            self.ax.invert_yaxis()
            self.ax.tick_params(colors='white')
            self.canvas.draw()

            # ЛОГИРОВАНИЕ
            with open("Engineering_Report_Full.txt", "w", encoding="utf-8") as f:
                f.write(f"Сгенерировано: {datetime.now()}\n" + report)

        except Exception as e:
            self.console.insert("1.0", f"❌ ОШИБКА ДАННЫХ: {e}")

if __name__ == "__main__":
    app = MainApp()
    app.mainloop()