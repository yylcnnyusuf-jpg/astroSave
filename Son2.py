import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import random
import math
import webbrowser
from datetime import datetime
import threading
import time


# ==========================================
# 1. MATEMATİKSEL VE FİZİKSEL MOTORLAR
# ==========================================
class PhysicsEngine:
    @staticmethod
    def meteor_simulation(v, m, d, angle_deg, h, dt=0.05):
        g, Cd = 9.81, 1.3
        angle = math.radians(angle_deg)
        area = math.pi * (d / 2) ** 2
        
        # DÜZELTME: Meteor aşağı doğru düşmeli (vy negatif olmalı)
        vx = v * math.cos(angle)
        vy = -v * math.sin(angle)
        
        x, y = 0, h
        
        while y > 0:
            speed = math.sqrt(vx ** 2 + vy ** 2)
            if speed < 1: 
                break
                
            # DÜZELTME: İrtifaya bağlı gerçekçi atmosfer yoğunluğu (Barometrik Formül)
            rho_air = 1.225 * math.exp(-y / 8500.0)
            
            drag = 0.5 * rho_air * (speed ** 2) * Cd * area
            
            # İvmeler (F=ma -> a = F/m)
            ax = -(drag / m) * (vx / speed)
            ay = -g - (drag / m) * (vy / speed)
            
            vx += ax * dt
            vy += ay * dt
            
            x += vx * dt
            y += vy * dt
            
        impact_speed = math.sqrt(vx ** 2 + vy ** 2)
        impact_energy = 0.5 * m * (impact_speed ** 2)
        return x, impact_speed, impact_energy

    @staticmethod
    def calculate_impact(lat, lon, dist, az):
        # DÜZELTME: Haversine ileri yön (Destination) algoritması tam doğrulandı
        R = 6371000  # Dünya yarıçapı (metre)
        lat1 = math.radians(lat)
        lon1 = math.radians(lon)
        bearing = math.radians(az)

        lat2 = math.asin(math.sin(lat1) * math.cos(dist / R) + 
                         math.cos(lat1) * math.sin(dist / R) * math.cos(bearing))
        
        lon2 = lon1 + math.atan2(math.sin(bearing) * math.sin(dist / R) * math.cos(lat1),
                                 math.cos(dist / R) - math.sin(lat1) * math.sin(lat2))
                                 
        return math.degrees(lat2), math.degrees(lon2)

    @staticmethod
    def haversine(lat1, lon1, lat2, lon2):
        R = 6371
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi, dlambda = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
        a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
        return R * (2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)))

    @staticmethod
    def plume_dispersion(wind_speed, leak_rate, distance):
        if distance <= 0: return leak_rate
        dispersion_factor = 1 / (1 + (distance * 0.1))
        concentration = (leak_rate / (wind_speed + 0.1)) * dispersion_factor
        return concentration


# ==========================================
# 2. ÖZELLEŞTİRİLMİŞ ARAYÜZ BİLEŞENLERİ
# ==========================================
class ModernButton(tk.Button):
    def __init__(self, master, **kwargs):
        self.original_bg = kwargs.get('bg', '#2c3e50')
        self.hover_bg = self.lighten_color(self.original_bg)
        super().__init__(master, **kwargs, relief="flat", cursor="hand2", activeforeground="white")
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)

    def on_enter(self, e):
        if self['state'] != 'disabled':
            self['bg'] = self.hover_bg

    def on_leave(self, e):
        if self['state'] != 'disabled':
            self['bg'] = self.original_bg

    def lighten_color(self, hex_color):
        hex_color = hex_color.lstrip('#')
        if not hex_color: return "#ffffff"
        try:
            rgb = tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
            new_rgb = tuple(min(255, c + 40) for c in rgb)
            return '#%02x%02x%02x' % new_rgb
        except:
            return hex_color


class StyledEntry(tk.Frame):
    def __init__(self, master, label_text, default_val="", width=15, **kwargs):
        super().__init__(master, bg=kwargs.get('bg_color', "#0D1117"))
        self.lbl = tk.Label(self, text=label_text, bg=self['bg'], fg=kwargs.get('fg_color', "#58A6FF"),
                            font=("Segoe UI", 9, "bold"))
        self.lbl.pack(anchor="w", pady=(2, 1))
        self.entry = tk.Entry(self, font=("Consolas", 11), width=width, bg="#161B22", fg="white",
                              insertbackground="white", relief="solid", borderwidth=1)
        self.entry.insert(0, default_val)
        self.entry.pack(fill="x")

    def get(self):
        return self.entry.get()


# ==========================================
# 3. ANA UYGULAMA SINIFI
# ==========================================
class CommandCenterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AFAD STRATEJİK KOMUTA MERKEZİ v6.0")
        self.root.geometry("1450x950")
        self.root.configure(bg="#0D1117")
        self.root.state('zoomed')

        self.current_report_data = ""
        self.setup_ui()
        self.update_clock()

    def setup_ui(self):
        # --- HEADER ---
        self.header = tk.Frame(self.root, bg="#161B22", height=80)
        self.header.pack(fill="x", side="top")

        title_lbl = tk.Label(self.header, text="🛡️ AFAD STRATEJİK YÖNETİM & SİMÜLASYON MERKEZİ", fg="#58A6FF",
                             bg="#161B22", font=("Segoe UI", 24, "bold"))
        title_lbl.pack(side="left", padx=30, pady=20)

        self.clock_label = tk.Label(self.header, fg="#8B949E", bg="#161B22", font=("Consolas", 16, "bold"))
        self.clock_label.pack(side="right", padx=30, pady=20)

        # --- SEKME STİLLERİ ---
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TNotebook", background="#0D1117", borderwidth=0)
        style.configure("TNotebook.Tab", padding=[25, 12], font=("Segoe UI", 12, "bold"), background="#21262D",
                        foreground="#8B949E")
        style.map("TNotebook.Tab", background=[("selected", "#58A6FF")], foreground=[("selected", "white")])
        style.configure("Horizontal.TProgressbar", troughcolor="#161B22", bordercolor="#0D1117", background="#238636")

        self.tabControl = ttk.Notebook(self.root)

        # Sekme Frameleri
        self.tab_met = tk.Frame(self.tabControl, bg="#0D1117")
        self.tab_eq = tk.Frame(self.tabControl, bg="#1B120B")
        self.tab_flood = tk.Frame(self.tabControl, bg="#0A192F")
        self.tab_fire = tk.Frame(self.tabControl, bg="#1A0F0F")
        self.tab_cbrn = tk.Frame(self.tabControl, bg="#1E2019")

        self.tabControl.add(self.tab_met, text="  ☄️ METEOROLOJİK TEHDİT  ")
        self.tabControl.add(self.tab_eq, text="  🏠 SİSMİK AKTİVİTE  ")
        self.tabControl.add(self.tab_flood, text="  🌊 HİDROLOJİK RİSK  ")
        self.tabControl.add(self.tab_fire, text="  🔥 YANGIN MÜDAHALE  ")
        self.tabControl.add(self.tab_cbrn, text="  ☣️ KBRN SIZINTISI  ")
        self.tabControl.pack(expand=1, fill="both", padx=15, pady=15)

        self.build_meteor_tab()
        self.build_earthquake_tab()
        self.build_flood_tab()
        self.build_fire_tab()
        self.build_cbrn_tab()

        # --- FOOTER ---
        self.footer = tk.Frame(self.root, bg="#161B22", height=50)
        self.footer.pack(fill="x", side="bottom")

        self.status_lbl = tk.Label(self.footer, text="Sistem Hazır. Modüller aktif.", fg="#39FF14", bg="#161B22",
                                   font=("Consolas", 11))
        self.status_lbl.pack(side="left", padx=20, pady=10)

        tk.Label(self.footer, text="© 2026 AFAD STRATEJİK YÖNETİM MERKEZİ | v6.0", fg="#8B949E", bg="#161B22",
                 font=("Segoe UI", 10)).pack(side="right", padx=20, pady=10)

    # ==========================================
    # YARDIMCI FONKSİYONLAR
    # ==========================================
    def update_clock(self):
        now = datetime.now().strftime("%d/%m/%Y | %H:%M:%S")
        self.clock_label.config(text=now)
        self.root.after(1000, self.update_clock)

    def log_status(self, message, color="#39FF14"):
        time_str = datetime.now().strftime("%H:%M:%S")
        self.status_lbl.config(text=f"[{time_str}] {message}", fg=color)

    def open_gmaps(self, lat, lon):
        if lat and lon:
            url = f"https://www.google.com/maps?q={lat},{lon}"
            webbrowser.open(url)
            self.log_status(f"Harita açıldı: {lat}, {lon}")
        else:
            messagebox.showwarning("Uyarı", "Geçerli bir koordinat bulunamadı!")

    def export_report(self):
        if not self.current_report_data:
            messagebox.showinfo("Bilgi", "Dışa aktarılacak bir rapor bulunmuyor. Önce analiz yapın.")
            return

        file_path = filedialog.asksaveasfilename(defaultextension=".txt",
                                                 filetypes=[("Text Files", "*.txt")],
                                                 title="Raporu Kaydet",
                                                 initialfile=f"AFAD_Rapor_{datetime.now().strftime('%Y%m%d_%H%M')}.txt")
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write("T.C. İÇİŞLERİ BAKANLIĞI AFET VE ACİL DURUM YÖNETİMİ BAŞKANLIĞI\n")
                    f.write("RESMİ SİMÜLASYON VE ANALİZ RAPORU\n")
                    f.write("=" * 60 + "\n")
                    f.write(f"Tarih: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
                    f.write("=" * 60 + "\n\n")
                    f.write(self.current_report_data)
                    f.write("\n\n" + "=" * 60 + "\n")
                    f.write("UYARI: Bu belge simülasyon verileri içermektedir. Stratejik planlama amaçlıdır.")

                self.log_status(f"Rapor başarıyla kaydedildi: {file_path}")
                messagebox.showinfo("Başarılı", "Rapor başarıyla dışa aktarıldı.")
            except Exception as e:
                messagebox.showerror("Hata", f"Rapor kaydedilirken hata oluştu:\n{e}")

    def simulate_progress(self, progress_var, button, callback, time_sec=2.0):
        button.config(state="disabled")
        progress_var.set(0)

        def task():
            steps = 20
            sleep_time = time_sec / steps
            for i in range(steps + 1):
                time.sleep(sleep_time)
                progress_var.set(i * (100 / steps))
                self.root.update_idletasks()
            self.root.after(0, lambda: self._finish_simulation(button, callback))

        threading.Thread(target=task, daemon=True).start()

    def _finish_simulation(self, button, callback):
        button.config(state="normal")
        callback()

    # ==========================================
    # SEKME 1: METEOROLOJİK TEHDİT (GÖKTAŞI)
    # ==========================================
    def build_meteor_tab(self):
        f_main = tk.Frame(self.tab_met, bg="#0D1117", padx=20, pady=20)
        f_main.pack(fill="both", expand=True)

        f_left = tk.Frame(f_main, bg="#0D1117", width=250)
        f_left.pack(side="left", fill="y", padx=(0, 20))

        tk.Label(f_left, text="☄️ GİRDİLER", fg="#58A6FF", bg="#0D1117", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 5))

        tk.Label(f_left, text="HEDEF BÖLGE:", bg="#0D1117", fg="#58A6FF", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.city_met = ttk.Combobox(f_left, values=["Malatya", "İstanbul", "Ankara", "İzmir", "Kahramanmaraş", "Hatay"],
                                    font=("Segoe UI", 10), width=25)
        self.city_met.pack(pady=(0, 10), anchor="w")
        self.city_met.set("Malatya")

        self.met_inputs = {}

        f_param = tk.LabelFrame(f_left, text=" Parametreler ", bg="#0D1117", fg="#58A6FF", font=("Segoe UI", 10, "bold"), bd=1)
        f_param.pack(fill="x", pady=5, ipadx=5, ipady=5)

        # Varsayılan değerler güncellendi (Örn: kütle 5 milyon kg)
        fields = [
            ("Hız (m/s)", "15000"), ("Kütle (kg)", "5000000"),
            ("Çap (m)", "15"), ("Açı (°)", "45"),
            ("Yükseklik(m)", "100000"), ("Azimut (°)", "90"),
            ("Enlem", "38.355"), ("Boylam", "38.309")
        ]

        row_idx = 0
        col_idx = 0
        for f, val in fields:
            entry = StyledEntry(f_param, f, default_val=val, bg_color="#0D1117", fg_color="#8B949E", width=12)
            entry.grid(row=row_idx, column=col_idx, padx=5, pady=2, sticky="ew")
            self.met_inputs[f] = entry
            col_idx += 1
            if col_idx > 1:
                col_idx = 0
                row_idx += 1

        self.met_progress = tk.DoubleVar()
        ttk.Progressbar(f_left, variable=self.met_progress, maximum=100, style="Horizontal.TProgressbar").pack(fill="x", pady=(15, 5))

        self.btn_run_met = ModernButton(f_left, text="📡 ANALİZİ BAŞLAT", bg="#238636", fg="white",
                                        font=("Segoe UI", 12, "bold"), command=self.trigger_met, pady=6)
        self.btn_run_met.pack(fill="x", pady=5)

        self.lbl_impact = tk.Label(f_left, text="🎯 Düşme Konumu:\nBekleniyor...", bg="#0D1117", fg="#f39c12", font=("Consolas", 10, "bold"), justify="left")
        self.lbl_impact.pack(anchor="w", pady=(5, 5))

        self.btn_map_met = ModernButton(f_left, text="🗺️ HARİTADA GÖR", bg="#1f6feb", fg="white",
                                        font=("Segoe UI", 11, "bold"),
                                        command=lambda: self.open_gmaps(self.cur_met_impact[0], self.cur_met_impact[1]),
                                        pady=6)
        self.btn_map_met.config(state="disabled")
        self.btn_map_met.pack(fill="x", pady=5)

        f_right = tk.Frame(f_main, bg="#010409", bd=1, relief="solid", highlightbackground="#30363D")
        f_right.pack(side="right", expand=True, fill="both")

        f_right_top = tk.Frame(f_right, bg="#161B22", height=40)
        f_right_top.pack(fill="x", side="top")
        ModernButton(f_right_top, text="📄 Raporu Dışa Aktar", bg="#30363D", fg="#58A6FF", font=("Segoe UI", 10, "bold"),
                     command=self.export_report).pack(side="right", padx=10, pady=5)

        self.txt_met = tk.Text(f_right, bg="#010409", fg="#39FF14", font=("Consolas", 14), padx=25, pady=25, borderwidth=0)
        self.txt_met.pack(expand=True, fill="both")

        self.cur_met_impact = [None, None]

    def trigger_met(self):
        self.lbl_impact.config(text="🎯 Hesaplanıyor...", fg="#f39c12")
        self.log_status("Atmosferik giriş simülasyonu başlatıldı...", "#f39c12")
        self.simulate_progress(self.met_progress, self.btn_run_met, self.run_met_ui, time_sec=1.5)

    def run_met_ui(self):
        try:
            city = self.city_met.get()
            v = float(self.met_inputs["Hız (m/s)"].get())
            m = float(self.met_inputs["Kütle (kg)"].get())
            d = float(self.met_inputs["Çap (m)"].get())
            a = float(self.met_inputs["Açı (°)"].get())
            h = float(self.met_inputs["Yükseklik(m)"].get())
            lat = float(self.met_inputs["Enlem"].get())
            lon = float(self.met_inputs["Boylam"].get())
            az = float(self.met_inputs["Azimut (°)"].get())

            dist, imp_v, energy = PhysicsEngine.meteor_simulation(v, m, d, a, h)
            lat2, lon2 = PhysicsEngine.calculate_impact(lat, lon, dist, az)

            self.lbl_impact.config(text=f"🎯 Düşme Konumu:\nEnlem: {lat2:.5f}\nBoylam: {lon2:.5f}", fg="#39FF14")

            energy_kt = energy / 4.184e12
            crater_r = ((energy / 1e6) ** (1 / 3)) / 2 if energy > 0 else 0
            eq_equivalent = (math.log10(max(energy, 1)) - 4.8) / 1.5 if energy > 0 else 0
            blast_radius_km = 1.5 * (energy_kt ** (1/3)) if energy_kt > 0 else 0
            thermal_radius_km = 2.0 * (energy_kt ** (1/3)) if energy_kt > 0 else 0
            
            if energy_kt > 1000:
                risk_level = "KÜRESEL/KITA ÇAPINDA YIKIM (Seviye 5)"
                note = "Uluslararası afet alarmı! Çarpma kışına (impact winter) karşı ulusal rezervler açılmalıdır."
            elif energy_kt > 50:
                risk_level = "BÖLGESEL AFET (Seviye 4)"
                note = "Geniş çaplı tahliye! Sismik şok ve termal radyasyon dalgası için çevre illerdeki hastaneler teyakkuza geçirilmelidir."
            elif energy_kt > 1:
                risk_level = "YEREL YIKIM (Seviye 3)"
                note = "Çarpma alanında atmosferik kirlilik riski yüksektir. Ekiplerin KBRN (Seviye A) kıyafetleri ile sahaya girmesi zorunludur. Bölge 5km çapında karantinaya alınmalıdır."
            else:
                risk_level = "DÜŞÜK/ORTA TEHLİKE (Seviye 1-2)"
                note = "Sınırlı hasar. Düşen meteor parçaları (meteorit) incelenmesi için bölge kordon altına alınmalı, hava sahası uçuşlara kapatılmalıdır."

            self.cur_met_impact = [lat2, lon2]

            amb = max(1, int(blast_radius_km * 15))
            itf = max(1, int(thermal_radius_km * 10))
            afad = max(1, int(crater_r / 5))

            res = f"GÖKBİLİMSEL ÇARPIŞMA ANALİZ RAPORU\n"
            res += f"{'-' * 55}\n"
            res += f"📍 HEDEF BÖLGE     : {city.upper()}\n"
            res += f"🌐 GİRİŞ KOORDİNATI: {lat:.5f}, {lon:.5f}\n"
            res += f"🎯 ÇARPMA KOORDİNAT: {lat2:.5f}, {lon2:.5f}\n"
            res += f"📏 UÇUŞ MESAFESİ   : {dist / 1000:.2f} km\n"
            res += f"💥 ÇARPMA ENERJİSİ : {energy_kt:.4f} Kiloton TNT\n"
            res += f"🕳️ KRATER YARIÇAPI : {crater_r:.2f} metre\n\n"
            
            res += f"[DETAYLI ETKİ VE RİSK ANALİZİ]\n"
            res += f"⚠️ TEHLİKE SEVİYESİ: {risk_level}\n"
            res += f"🫨 SİSMİK EŞDEĞER  : ~{eq_equivalent:.1f} Mw Büyüklüğünde Deprem\n"
            res += f"🔥 TERMAL ETKİ ÇAPI: {thermal_radius_km:.2f} km (1. Derece Yanık Riski)\n"
            res += f"💨 ŞOK DALGASI ÇAPI: {blast_radius_km:.2f} km (Yapısal Hasar Riski)\n\n"

            res += f"[LOJİSTİK SEVKİYAT PLANI]\n"
            res += f"🚑 Ambulans Ekibi  : {amb} Ünite\n"
            res += f"🚒 İtfaiye Aracı   : {itf} Ünite\n"
            res += f"🚨 AFAD Arama Kurt : {afad} Ünite\n\n"
            res += f"📝 [STRATEJİK NOT]: {note}"

            self.txt_met.delete("1.0", tk.END)
            self.txt_met.insert(tk.END, res)
            self.current_report_data = res
            self.btn_map_met.config(state="normal")
            self.log_status("Göktaşı detaylı analizi tamamlandı.", "#39FF14")

        except Exception as e:
            messagebox.showerror("Hata", f"Veri girişinde hata oluştu. Lütfen sayısal değerler girin.\nDetay: {e}")
            self.log_status("Analiz başarısız.", "red")

    # ==========================================
    # SEKME 2: SİSMİK AKTİVİTE (DEPREM)
    # ==========================================
    def build_earthquake_tab(self):
        f_main = tk.Frame(self.tab_eq, bg="#1B120B", padx=30, pady=30)
        f_main.pack(fill="both", expand=True)

        tk.Label(f_main, text="⚡ SİSMİK TEHLİKE VE HASAR TAHMİN MERKEZİ", bg="#E28743", fg="white",
                 font=("Segoe UI", 18, "bold"), pady=10).pack(fill="x", pady=(0, 20))

        f_content = tk.Frame(f_main, bg="#1B120B")
        f_content.pack(fill="both", expand=True)

        f_left = tk.Frame(f_content, bg="#1B120B")
        f_left.pack(side="left", fill="y", padx=(0, 20))

        tk.Label(f_left, text="ODAK ŞEHİR:", bg="#1B120B", fg="#E28743", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.city_eq = ttk.Combobox(f_left, values=["Malatya", "İstanbul", "Ankara", "İzmir", "Kahramanmaraş", "Hatay"],
                                    font=("Segoe UI", 13), width=23)
        self.city_eq.pack(pady=(0, 15))
        self.city_eq.set("Malatya")

        self.eq_inputs = {}
        fields = [("Büyüklük (Mw)", "7.2"), ("Derinlik (km)", "7.0"), ("Enlem", "38.3552"), ("Boylam", "38.3095")]
        for f, val in fields:
            entry = StyledEntry(f_left, f, default_val=val, bg_color="#1B120B", fg_color="#E28743", width=25)
            entry.pack(fill="x", pady=2)
            self.eq_inputs[f] = entry

        tk.Label(f_left, text="ZEMİN SINIFI:", bg="#1B120B", fg="#E28743", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(10, 0))
        self.soil_type = ttk.Combobox(f_left,
                                      values=["A (Sert Kaya)", "B (Kaya)", "C (Sıkı Zemin)", "D (Yumuşak Zemin)", "E (Sıvılaşabilir Zemin)"], 
                                      font=("Segoe UI", 13), width=23)
        self.soil_type.pack(pady=(0, 15))
        self.soil_type.set("D (Yumuşak Zemin)")

        self.eq_progress = tk.DoubleVar()
        ttk.Progressbar(f_left, variable=self.eq_progress, maximum=100, style="Horizontal.TProgressbar").pack(fill="x", pady=(10, 5))

        self.btn_run_eq = ModernButton(f_left, text="📡 ANALİZİ BAŞLAT", bg="#E28743", fg="white", font=("Segoe UI", 13, "bold"), command=self.trigger_eq, pady=8)
        self.btn_run_eq.pack(fill="x", pady=5)

        self.btn_map_eq = ModernButton(f_left, text="🗺️ HARİTADA GÖR", bg="#d35400", fg="white", font=("Segoe UI", 12, "bold"), command=lambda: self.open_gmaps(self.cur_eq_coords[0], self.cur_eq_coords[1]), pady=8)
        self.btn_map_eq.config(state="disabled")
        self.btn_map_eq.pack(fill="x", pady=5)

        f_right = tk.Frame(f_content, bg="#2D1B0E", bd=1, relief="solid", highlightbackground="#5e3a1f")
        f_right.pack(side="right", expand=True, fill="both")

        f_right_top = tk.Frame(f_right, bg="#3e2723", height=40)
        f_right_top.pack(fill="x", side="top")
        ModernButton(f_right_top, text="📄 Raporu Dışa Aktar", bg="#5d4037", fg="#ffcc80", font=("Segoe UI", 10, "bold"), command=self.export_report).pack(side="right", padx=10, pady=5)

        self.txt_eq = tk.Text(f_right, bg="#2D1B0E", fg="#F7B267", font=("Consolas", 14), padx=25, pady=25, borderwidth=0)
        self.txt_eq.pack(expand=True, fill="both")
        self.cur_eq_coords = [None, None]

    def trigger_eq(self):
        self.log_status("Sismik dalga yayılım modeli çalıştırılıyor...", "#E28743")
        self.simulate_progress(self.eq_progress, self.btn_run_eq, self.run_eq_ui, time_sec=2.0)

    def run_eq_ui(self):
        try:
            mag = float(self.eq_inputs["Büyüklük (Mw)"].get())
            depth = float(self.eq_inputs["Derinlik (km)"].get())
            eq_lat = float(self.eq_inputs["Enlem"].get())
            eq_lon = float(self.eq_inputs["Boylam"].get())
            city = self.city_eq.get()
            soil_index = self.soil_type.current()

            soil_amplification = 1.0 + (soil_index * 0.3)
            self.cur_eq_coords = [eq_lat, eq_lon]

            energy_joules = 10 ** (1.5 * mag + 4.8)
            energy_tons_tnt = energy_joules / (4.184 * 10 ** 9)

            hypocentral_dist = math.sqrt(depth ** 2 + 10 ** 2)
            intensity = (1.5 * mag - 1.5) - 3.0 * math.log10(hypocentral_dist / 10.0) + (soil_amplification - 1) * 2
            intensity = max(1.0, min(12.0, intensity))

            if intensity < 5.0:
                damage_prob = 0.5
            else:
                damage_prob = min(100.0, (2 ** (intensity - 5)) * 2.0 * soil_amplification)

            base_factor = damage_prob * (mag ** 1.5) / (depth * 0.4 if depth > 0 else 1)

            amb = max(2, int(base_factor * 4.5))
            itf = max(1, int(base_factor * 2.2))
            afad = max(2, int(base_factor * 5.0))
            k9 = max(0, int(base_factor * 0.8))
            is_makinesi = max(0, int(base_factor * 3.5))

            res = f"SİSMİK TEHLİKE VE YAPI HASAR RAPORU\n"
            res += f"{'-' * 55}\n"
            res += f"📍 LOKASYON          : {city.upper()} ({eq_lat}, {eq_lon})\n"
            res += f"📈 BÜYÜKLÜK (Mw)     : {mag:.1f}\n"
            res += f"🕳️ DERİNLİK          : {depth:.1f} km\n"
            res += f"🌍 ZEMİN SINIFI      : {self.soil_type.get()}\n"
            res += f"💥 SALINAN ENERJİ    : ~{energy_tons_tnt:,.0f} Ton TNT\n"
            res += f"📏 MAKSİMUM ŞİDDET   : {intensity:.1f} (Mercalli - Zemin Etkisi Dahil)\n"
            res += f"⚠️ YAPISAL ÇÖKME RİSKİ: %{damage_prob:.1f} (Merkez Üssü - Ağır Hasar)\n\n"
            res += f"[ACİL MÜDAHALE KAPASİTE İHTİYACI]\n"
            res += f"🚑 Ambulans          : {amb}\n"
            res += f"🚒 İtfaiye/Arama     : {itf}\n"
            res += f"🚨 AFAD Personeli    : {afad * 5} (Tahmini {afad} Tim)\n"
            res += f"🐕 K9 Arama Köpeği   : {k9}\n"
            res += f"🚜 Ağır İş Makinesi  : {is_makinesi}\n\n"

            if intensity >= 8.5:
                res += f"📝 [STRATEJİK NOT]: YIKICI ETKİ! Uluslararası yardım (Seviye 4) çağrısı acilen onaylanmalıdır."
            elif intensity >= 6.5:
                res += f"📝 [STRATEJİK NOT]: Bölgesel yıkımlar raporlanabilir. Kritik altyapı acil denetlenmeli."
            else:
                res += f"📝 [STRATEJİK NOT]: Düşük hasar riski. Yapısal olmayan hasarlar görülebilir."

            self.txt_eq.delete("1.0", tk.END)
            self.txt_eq.insert(tk.END, res)
            self.current_report_data = res
            self.btn_map_eq.config(state="normal")
            self.log_status("Sismik analiz tamamlandı.", "#39FF14")

        except Exception as e:
            messagebox.showerror("Hata", f"Lütfen geçerli sayısal değerler girin.\nDetay: {e}")
            self.log_status("Sismik analiz hatası.", "red")

    # ==========================================
    # SEKME 3: HİDROLOJİK RİSK (SEL)
    # ==========================================
    def build_flood_tab(self):
        f_main = tk.Frame(self.tab_flood, bg="#0A192F", padx=30, pady=30)
        f_main.pack(fill="both", expand=True)

        tk.Label(f_main, text="🌊 TAŞKIN VE DEBİ TAKİP TERMİNALİ", bg="#00B7FF", fg="white", font=("Segoe UI", 18, "bold"), pady=10).pack(fill="x", pady=(0, 20))

        f_content = tk.Frame(f_main, bg="#0A192F")
        f_content.pack(fill="both", expand=True)

        f_left = tk.Frame(f_content, bg="#0A192F")
        f_left.pack(side="left", fill="y", padx=(0, 20))

        self.flood_inputs = {}
        fields = [("Enlem", "41.020"), ("Boylam", "40.523"), ("Yağış Şiddeti (kg/m2)", "120"), ("Toprak Doygunluğu (%)", "85")]
        for f, val in fields:
            entry = StyledEntry(f_left, f, default_val=val, bg_color="#0A192F", fg_color="#00B7FF", width=20)
            entry.pack(fill="x", pady=5)
            self.flood_inputs[f] = entry

        self.flood_progress = tk.DoubleVar()
        ttk.Progressbar(f_left, variable=self.flood_progress, maximum=100, style="Horizontal.TProgressbar").pack(fill="x", pady=(15, 5))

        self.btn_run_flood = ModernButton(f_left, text="🔍 HİDROLOJİK ANALİZ", bg="#008CBA", fg="white", font=("Segoe UI", 13, "bold"), command=self.trigger_flood, pady=8)
        self.btn_run_flood.pack(fill="x", pady=5)

        self.btn_map_flood = ModernButton(f_left, text="🗺️ RİSK BÖLGESİNİ GÖR", bg="#005f73", fg="white", font=("Segoe UI", 12, "bold"), command=lambda: self.open_gmaps(self.cur_flood_coords[0], self.cur_flood_coords[1]), pady=8)
        self.btn_map_flood.config(state="disabled")
        self.btn_map_flood.pack(fill="x", pady=5)

        f_right = tk.Frame(f_content, bg="#112240", bd=1, relief="solid", highlightbackground="#003f5c")
        f_right.pack(side="right", expand=True, fill="both")

        f_right_top = tk.Frame(f_right, bg="#0d1b2a", height=40)
        f_right_top.pack(fill="x", side="top")
        ModernButton(f_right_top, text="📄 Raporu Dışa Aktar", bg="#1b263b", fg="#00B7FF", font=("Segoe UI", 10, "bold"), command=self.export_report).pack(side="right", padx=10, pady=5)

        self.txt_flood = tk.Text(f_right, bg="#112240", fg="#00B7FF", font=("Consolas", 14), padx=25, pady=25, borderwidth=0)
        self.txt_flood.pack(expand=True, fill="both")
        self.cur_flood_coords = [None, None]

    def trigger_flood(self):
        self.log_status("Havza debi tahmini hesaplanıyor...", "#00B7FF")
        self.simulate_progress(self.flood_progress, self.btn_run_flood, self.run_flood_ui, time_sec=1.5)

    def run_flood_ui(self):
        try:
            lat = float(self.flood_inputs["Enlem"].get())
            lon = float(self.flood_inputs["Boylam"].get())
            rain = float(self.flood_inputs["Yağış Şiddeti (kg/m2)"].get())
            saturation = float(self.flood_inputs["Toprak Doygunluğu (%)"].get())
            self.cur_flood_coords = [lat, lon]

            area_ha = (rain * 1.5) + (saturation * 5.0) + random.randint(10, 50)
            bot = max(1, int(area_ha / 80))
            amb = max(1, int(area_ha / 200))
            afad = max(1, int(area_ha / 150))
            heli = 1 if area_ha > 500 else 0

            res = f"HİDROLOJİK TAŞKIN VE SEL RAPORU\n"
            res += f"{'-' * 50}\n"
            res += f"📍 KOORDİNATLAR    : {lat}, {lon}\n"
            res += f"🌧️ YAĞIŞ İNTENSİTESİ: {rain} kg/m²\n"
            res += f"💧 ZEMİN DOYGUNLUĞU : %{saturation}\n"
            res += f"📏 BEKLENEN TAŞKIN ALANI: ~{area_ha:.0f} Hektar\n\n"
            res += f"[BÖLGESEL SEVKİYAT EMRİ]\n"
            res += f"🚤 Zodyak Kurtarma Botu: {bot}\n"
            res += f"🚑 112 Acil Ambulans   : {amb}\n"
            res += f"🚨 AFAD Sualtı Ekibi   : {afad}\n"
            res += f"🚁 Tahliye Helikopteri : {heli}\n\n"
            res += f"📝 [STRATEJİK NOT]: Yüksek zemin doygunluğu (%{saturation}) heyelan riskini tetiklemektedir."

            self.txt_flood.delete("1.0", tk.END)
            self.txt_flood.insert(tk.END, res)
            self.current_report_data = res
            self.btn_map_flood.config(state="normal")
            self.log_status("Hidrolojik analiz tamamlandı.", "#39FF14")

        except Exception as e:
            messagebox.showerror("Hata", "Lütfen geçerli değerler girin.")
            self.log_status("Sel analizi hatası.", "red")

    # ==========================================
    # SEKME 4: YANGIN MÜDAHALE
    # ==========================================
    def build_fire_tab(self):
        f_main = tk.Frame(self.tab_fire, bg="#1A0F0F", padx=30, pady=30)
        f_main.pack(fill="both", expand=True)

        tk.Label(f_main, text="🔥 ORMAN VE BÜYÜK ENDÜSTRİYEL YANGIN SİSTEMİ", bg="#FF4B2B", fg="white", font=("Impact", 22), pady=10).pack(fill="x", pady=(0, 20))

        f_content = tk.Frame(f_main, bg="#1A0F0F")
        f_content.pack(fill="both", expand=True)

        f_left = tk.Frame(f_content, bg="#1A0F0F")
        f_left.pack(side="left", fill="y", padx=(0, 20))

        self.fire_inputs = {}
        fields = [("Enlem", "37.034"), ("Boylam", "28.252"), ("Sıcaklık (°C)", "42"), ("Rüzgar Hızı (km/h)", "45"), ("Nem (%)", "12")]
        for f, val in fields:
            entry = StyledEntry(f_left, f, default_val=val, bg_color="#1A0F0F", fg_color="#FF4B2B", width=20)
            entry.pack(fill="x", pady=4)
            self.fire_inputs[f] = entry

        self.fire_progress = tk.DoubleVar()
        ttk.Progressbar(f_left, variable=self.fire_progress, maximum=100, style="Horizontal.TProgressbar").pack(fill="x", pady=(15, 5))

        self.btn_run_fire = ModernButton(f_left, text="🔥 ANALİZ VE MÜDAHALE", bg="#FF416C", fg="white", font=("Segoe UI", 13, "bold"), command=self.trigger_fire, pady=8)
        self.btn_run_fire.pack(fill="x", pady=5)

        self.btn_map_fire = ModernButton(f_left, text="🗺️ HARİTADA GÖR", bg="#d35400", fg="white", font=("Segoe UI", 12, "bold"), command=lambda: self.open_gmaps(self.cur_fire_coords[0], self.cur_fire_coords[1]), pady=8)
        self.btn_map_fire.config(state="disabled")
        self.btn_map_fire.pack(fill="x", pady=5)

        f_right = tk.Frame(f_content, bg="#2D1A1A", bd=1, relief="solid", highlightbackground="#801010")
        f_right.pack(side="right", expand=True, fill="both")

        f_right_top = tk.Frame(f_right, bg="#4a1515", height=40)
        f_right_top.pack(fill="x", side="top")
        ModernButton(f_right_top, text="📄 Raporu Dışa Aktar", bg="#6b1e1e", fg="#ffcccc", font=("Segoe UI", 10, "bold"), command=self.export_report).pack(side="right", padx=10, pady=5)

        self.txt_fire = tk.Text(f_right, bg="#1c0b0b", fg="#FF4B2B", font=("Consolas", 14), padx=25, pady=25, borderwidth=0)
        self.txt_fire.pack(expand=True, fill="both")
        self.cur_fire_coords = [None, None]

    def trigger_fire(self):
        self.log_status("Termal yayılım ve rüzgar modeli hesaplanıyor...", "#FF4B2B")
        self.simulate_progress(self.fire_progress, self.btn_run_fire, self.run_fire_ui, time_sec=1.5)

    def run_fire_ui(self):
        try:
            lat = float(self.fire_inputs["Enlem"].get())
            lon = float(self.fire_inputs["Boylam"].get())
            temp = float(self.fire_inputs["Sıcaklık (°C)"].get())
            wind = float(self.fire_inputs["Rüzgar Hızı (km/h)"].get())
            humidity = float(self.fire_inputs["Nem (%)"].get())
            self.cur_fire_coords = [lat, lon]

            risk_score = (temp * 1.5) + (wind * 2.0) - humidity
            itf = max(2, int(risk_score / 15))
            hel = max(0, int(risk_score / 35))
            plane = max(0, int(risk_score / 60))
            amb = max(1, int(risk_score / 25))

            res = f"YANGIN İLERLEME VE MÜDAHALE RAPORU\n"
            res += f"{'-' * 50}\n"
            res += f"📍 LOKASYON          : {lat:.4f} N, {lon:.4f} E\n"
            res += f"🌡️ ÇEVRE SICAKLIĞI   : {temp} °C\n"
            res += f"💨 RÜZGAR HIZI       : {wind} km/h (Kritik)\n"
            res += f"💧 BAĞIL NEM         : %{humidity}\n"
            res += f"📊 HESAPLANAN RİSK   : {'KIRMIZI ALARM (Seviye 4)' if risk_score > 100 else 'TURUNCU ALARM (Seviye 3)'}\n\n"
            res += f"[HAVA VE KARA UNSURLARI]\n"
            res += f"🚒 Orman İtfaiye Arazözü : {itf}\n"
            res += f"🚁 Yangın Söndürme Hel.  : {hel}\n"
            res += f"🛩️ Amfibik Uçak          : {plane}\n"
            res += f"🚑 Bekleyen Ambulans     : {amb}\n\n"
            res += f"📝 [STRATEJİK NOT]: Rüzgar altı yönündeki yerleşim yerleri acil boşaltılmalıdır."

            self.txt_fire.delete("1.0", tk.END)
            self.txt_fire.insert(tk.END, res)
            self.current_report_data = res
            self.btn_map_fire.config(state="normal")
            self.log_status("Yangın simülasyonu tamamlandı.", "#39FF14")

        except Exception as e:
            messagebox.showerror("Hata", "Lütfen geçerli veri girin.")
            self.log_status("Yangın analizi hatası.", "red")

    # ==========================================
    # SEKME 5: KBRN (CBRN) YENİ MODÜL
    # ==========================================
    def build_cbrn_tab(self):
        f_main = tk.Frame(self.tab_cbrn, bg="#1E2019", padx=30, pady=30)
        f_main.pack(fill="both", expand=True)

        tk.Label(f_main, text="☣️ KBRN (KİMYASAL, BİYOLOJİK, RADYOLOJİK) TEHDİT ANALİZİ", bg="#D4B012", fg="black", font=("Impact", 20), pady=10).pack(fill="x", pady=(0, 20))

        f_content = tk.Frame(f_main, bg="#1E2019")
        f_content.pack(fill="both", expand=True)

        f_left = tk.Frame(f_content, bg="#1E2019")
        f_left.pack(side="left", fill="y", padx=(0, 20))

        tk.Label(f_left, text="MADDE TİPİ:", bg="#1E2019", fg="#D4B012", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.cbrn_type = ttk.Combobox(f_left, values=["Klorin (Toksik Gaz)", "Sarin (Sinir Gazı)", "Radyoaktif Sızıntı (Sezyum-137)", "Şarbon (Biyolojik)"], font=("Segoe UI", 12), width=23)
        self.cbrn_type.pack(pady=(0, 15))
        self.cbrn_type.set("Klorin (Toksik Gaz)")

        self.cbrn_inputs = {}
        fields = [("Sızıntı Miktarı (kg/h)", "500"), ("Rüzgar Hızı (m/s)", "5"), ("Enlem", "39.920"), ("Boylam", "32.854")]
        for f, val in fields:
            entry = StyledEntry(f_left, f, default_val=val, bg_color="#1E2019", fg_color="#D4B012", width=20)
            entry.pack(fill="x", pady=4)
            self.cbrn_inputs[f] = entry

        self.cbrn_progress = tk.DoubleVar()
        ttk.Progressbar(f_left, variable=self.cbrn_progress, maximum=100, style="Horizontal.TProgressbar").pack(fill="x", pady=(15, 5))

        self.btn_run_cbrn = ModernButton(f_left, text="☣️ TOKSİSİTE MODELLE", bg="#8B8000", fg="white", font=("Segoe UI", 13, "bold"), command=self.trigger_cbrn, pady=8)
        self.btn_run_cbrn.pack(fill="x", pady=5)

        self.btn_map_cbrn = ModernButton(f_left, text="🗺️ RİSK ZONUNU GÖR", bg="#556B2F", fg="white", font=("Segoe UI", 12, "bold"), command=lambda: self.open_gmaps(self.cur_cbrn_coords[0], self.cur_cbrn_coords[1]), pady=8)
        self.btn_map_cbrn.config(state="disabled")
        self.btn_map_cbrn.pack(fill="x", pady=5)

        f_right = tk.Frame(f_content, bg="#2B2E24", bd=1, relief="solid", highlightbackground="#8B8000")
        f_right.pack(side="right", expand=True, fill="both")

        f_right_top = tk.Frame(f_right, bg="#3E4233", height=40)
        f_right_top.pack(fill="x", side="top")
        ModernButton(f_right_top, text="📄 Raporu Dışa Aktar", bg="#5C634B", fg="#FFFFE0", font=("Segoe UI", 10, "bold"), command=self.export_report).pack(side="right", padx=10, pady=5)

        self.txt_cbrn = tk.Text(f_right, bg="#191A14", fg="#D4B012", font=("Consolas", 14), padx=25, pady=25, borderwidth=0)
        self.txt_cbrn.pack(expand=True, fill="both")
        self.cur_cbrn_coords = [None, None]

    def trigger_cbrn(self):
        self.log_status("Gauss Tüyü (Plume) Dağılım Modeli çalıştırılıyor...", "#D4B012")
        self.simulate_progress(self.cbrn_progress, self.btn_run_cbrn, self.run_cbrn_ui, time_sec=2.0)

    def run_cbrn_ui(self):
        try:
            leak_rate = float(self.cbrn_inputs["Sızıntı Miktarı (kg/h)"].get())
            wind = float(self.cbrn_inputs["Rüzgar Hızı (m/s)"].get())
            lat = float(self.cbrn_inputs["Enlem"].get())
            lon = float(self.cbrn_inputs["Boylam"].get())
            agent = self.cbrn_type.get()
            self.cur_cbrn_coords = [lat, lon]

            conc_1km = PhysicsEngine.plume_dispersion(wind, leak_rate, 1.0)
            conc_5km = PhysicsEngine.plume_dispersion(wind, leak_rate, 5.0)
            evac_radius = min(20, max(1.0, (leak_rate / (wind + 1)) * 0.05))

            res = f"KBRN SIZINTI VE DAĞILIM RAPORU\n"
            res += f"{'-' * 50}\n"
            res += f"📍 LOKASYON          : {lat:.4f}, {lon:.4f}\n"
            res += f"☣️ TEHDİT TİPİ       : {agent}\n"
            res += f"💨 RÜZGAR HIZI       : {wind} m/s\n"
            res += f"⚠️ SIZINTI HIZI      : {leak_rate} kg/h\n\n"
            res += f"[TOKSİKOLOJİK YAYILIM TAHMİNİ]\n"
            res += f"➤ 1 Km Uzaklık Kons. : {conc_1km:.2f} mg/m³\n"
            res += f"➤ 5 Km Uzaklık Kons. : {conc_5km:.2f} mg/m³\n"
            res += f"🛑 ÖNERİLEN TAHLİYE  : Çap {evac_radius:.1f} km (Kırmızı Bölge)\n\n"
            res += f"📝 [STRATEJİK NOT]: Personel kesinlikle Seviye-A yalıtımlı giysi takımları olmadan 'Sıcak Bölge'ye girmemelidir."

            self.txt_cbrn.delete("1.0", tk.END)
            self.txt_cbrn.insert(tk.END, res)
            self.current_report_data = res
            self.btn_map_cbrn.config(state="normal")
            self.log_status("KBRN Analizi tamamlandı.", "#39FF14")

        except Exception as e:
            messagebox.showerror("Hata", "Lütfen geçerli değerler girin.")
            self.log_status("KBRN Analizi hatası.", "red")


if __name__ == "__main__":
    root = tk.Tk()
    app = CommandCenterApp(root)
    root.mainloop()