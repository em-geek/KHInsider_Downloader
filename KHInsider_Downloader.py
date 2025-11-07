import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from time import sleep
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import os
import requests
from selenium.webdriver.chrome.options import Options
from urllib.parse import urlparse, unquote
import urllib.request
import re
from datetime import datetime
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

class KHInsiderDownloader:
    def __init__(self, root):
        self.root = root
        self.root.title("KHInsider Downloader Pro")
        self.root.geometry("800x650")
        self.root.resizable(True, True)
        
        # Variables
        self.urls_var = tk.StringVar()
        self.espera_descarga_var = tk.IntVar(value=3)
        self.espera_final_var = tk.IntVar(value=180)
        self.monitor_var = tk.StringVar(value="Principal")
        self.descargas_multiples_var = tk.BooleanVar(value=True)
        self.downloading = False
        self.current_album = 0
        self.total_albums = 0
        self.album_urls = []
        
        self.create_widgets()
        
    def create_widgets(self):
        style = ttk.Style()
        style.theme_use('clam')

        # Frame principal
        main_frame = ttk.Frame(self.root, padding="15")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configurar grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Título
        title_label = ttk.Label(main_frame, text="🎵 KHInsider Downloader Pro", font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 5))
        
        # Subtítulo
        subtitle_label = ttk.Label(main_frame, 
                                  text="Descarga múltiples álbumes automáticamente - Soporta FLAC/MP3 + Todas las imágenes", 
                                  font=("Arial", 9), 
                                  foreground="gray")
        subtitle_label.grid(row=1, column=0, columnspan=2, pady=(0, 20))
        
        # Frame para URLs
        url_frame = ttk.LabelFrame(main_frame, text="📋 Lista de URLs de álbumes", padding="10")
        url_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 15))
        url_frame.columnconfigure(0, weight=1)
        
        # Área de texto para múltiples URLs
        self.urls_text = scrolledtext.ScrolledText(url_frame, height=4, width=70, font=("Consolas", 9))
        self.urls_text.grid(row=0, column=0, sticky=(tk.W, tk.E))
        
        # Frame de configuración avanzada
        config_frame = ttk.LabelFrame(main_frame, text="⚙️ Configuración Avanzada", padding="10")
        config_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 15))
        config_frame.columnconfigure(1, weight=1)

        # --- INICIO DEL CAMBIO (3.B) ---
        # Definimos un padding vertical uniforme para espaciar las filas
        pady_uniforme = 5 
        # --- FIN DEL CAMBIO ---

        # Tiempos de espera
        ttk.Label(config_frame, text="Espera entre descargas (segundos):").grid(row=0, column=0, sticky=tk.W, padx=(0, 10), pady=pady_uniforme)
        espera_descarga_spin = ttk.Spinbox(config_frame, from_=1, to=60, textvariable=self.espera_descarga_var, width=8)
        espera_descarga_spin.grid(row=0, column=1, sticky=tk.W, padx=(0, 20), pady=pady_uniforme)
        
        ttk.Label(config_frame, text="Espera final (segundos):").grid(row=0, column=2, sticky=tk.W, padx=(0, 10), pady=pady_uniforme)
        espera_final_spin = ttk.Spinbox(config_frame, from_=30, to=600, textvariable=self.espera_final_var, width=8)
        espera_final_spin.grid(row=0, column=3, sticky=tk.W, pady=pady_uniforme)
        
        # Configuración de monitor
        ttk.Label(config_frame, text="Monitor para navegador:").grid(row=1, column=0, sticky=tk.W, padx=(0, 10), pady=pady_uniforme)
        monitor_combo = ttk.Combobox(config_frame, textvariable=self.monitor_var, 
                                     values=["Principal", "Secundario", "Terciario"], 
                                     state="readonly", width=12)
        monitor_combo.grid(row=1, column=1, sticky=tk.W, padx=(0, 20), pady=pady_uniforme)
        
        # Permisos de descarga múltiple
        descargas_check = ttk.Checkbutton(config_frame, 
                                          text="Permitir múltiples descargas simultáneas",
                                          variable=self.descargas_multiples_var)
        descargas_check.grid(row=1, column=2, columnspan=2, sticky=tk.W, pady=pady_uniforme)
        # Botones
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=2, pady=(0, 20))
        
        self.download_button = ttk.Button(button_frame, text="🚀 Iniciar Descarga", command=self.start_download)
        self.download_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(button_frame, text="⏹️ Detener", command=self.stop_download, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        self.clear_button = ttk.Button(button_frame, text="🧹 Limpiar", command=self.clear_urls)
        self.clear_button.pack(side=tk.LEFT, padx=5)
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Label de progreso
        self.progress_label = ttk.Label(main_frame, text="Listo para comenzar", font=("Arial", 9))
        self.progress_label.grid(row=6, column=0, columnspan=2, pady=(0, 10))
        
        # Área de log
        log_frame = ttk.LabelFrame(main_frame, text="📝 Log de ejecución", padding="10")
        log_frame.grid(row=7, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=12, width=80, font=("Consolas", 8))
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configurar expansión
        main_frame.rowconfigure(7, weight=1)
        
        # Status bar
        self.status_var = tk.StringVar(value="🟢 Listo - Ingresa URLs y haz clic en Iniciar")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W, padding=(5, 2))
        status_bar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
    def clear_urls(self):
        """Limpia el área de URLs"""
        self.urls_text.delete(1.0, tk.END)
        
    def get_urls(self):
        """Obtiene y valida las URLs del área de texto"""
        text = self.urls_text.get(1.0, tk.END).strip()
        if not text:
            return []
        
        urls = []
        for line in text.split('\n'):
            line = line.strip()
            if line and line.startswith('http'):
                urls.append(line)
        
        return urls
        
    def log_message(self, message, level="info"):
        """Agrega un mensaje al área de log"""
        timestamp = f"[{datetime.now().strftime('%H:%M:%S')}]"
        
        if level == "error":
            self.log_text.insert(tk.END, f"❌ {timestamp} {message}\n")
        elif level == "warning":
            self.log_text.insert(tk.END, f"⚠️  {timestamp} {message}\n")
        elif level == "success":
            self.log_text.insert(tk.END, f"✅ {timestamp} {message}\n")
        else:
            self.log_text.insert(tk.END, f"🔵 {timestamp} {message}\n")
        
        self.log_text.see(tk.END)
        self.root.update_idletasks()
        
    def update_progress(self, current, total, message):
        """Actualiza la barra de progreso y el label"""
        progress = (current / total) * 100 if total > 0 else 0
        self.progress_var.set(progress)
        self.progress_label.config(text=f"📊 Progreso: {current}/{total} - {message}")
        self.status_var.set(f"🟡 Descargando: {current}/{total} álbumes - {message}")
        self.root.update_idletasks()
        
    def get_window_position(self, monitor):
        """Obtiene la posición de la ventana según el monitor seleccionado"""
        try:
            # Obtener información de los monitores
            self.root.update()
            
            if monitor == "Principal":
                return None  # Dejar que Selenium maneje la posición por defecto
            elif monitor == "Secundario":
                # Para monitor secundario, mover a la derecha del principal
                screen_width = self.root.winfo_screenwidth()
                return f"--window-position={screen_width + 100},100"
            elif monitor == "Terciario":
                # Para terciario, mover más a la derecha
                screen_width = self.root.winfo_screenwidth()
                return f"--window-position={screen_width * 2 + 100},100"
        except Exception as e:
            self.log_message(f"Error al configurar posición: {e}", "warning")
        
        return None
        
    def start_download(self):
        """Inicia el proceso de descarga múltiple"""
        self.album_urls = self.get_urls()
        if not self.album_urls:
            messagebox.showerror("Error", "Por favor ingresa al menos una URL válida")
            return
            
        self.total_albums = len(self.album_urls)
        self.current_album = 0
        self.downloading = True
        
        self.download_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.clear_button.config(state=tk.DISABLED)
        
        self.log_message(f"Iniciando descarga de {self.total_albums} álbumes...", "success")
        self.log_message(f"Configuración: Monitor {self.monitor_var.get()}, Múltiples descargas: {self.descargas_multiples_var.get()}", "info")
        
        # Ejecutar en un hilo separado
        thread = threading.Thread(target=self.download_multiple_albums)
        thread.daemon = True
        thread.start()
        
    def stop_download(self):
        """Detiene el proceso de descarga"""
        self.downloading = False
        self.status_var.set("🟠 Deteniendo...")
        self.log_message("Deteniendo descarga...", "warning")
        
    def download_multiple_albums(self):
        """Proceso principal para múltiples álbumes"""
        try:
            espera_descarga = self.espera_descarga_var.get()
            espera_final = self.espera_final_var.get()
            
            for i, url in enumerate(self.album_urls, 1):
                if not self.downloading:
                    break
                    
                self.current_album = i
                self.update_progress(i, self.total_albums, f"Álbum {i}")
                self.log_message(f"Procesando álbum {i}/{self.total_albums}: {url}", "success")
                
                # Descargar un álbum individual
                self.download_single_album(url, espera_descarga, espera_final)
                
            if self.downloading:
                self.log_message("¡Todos los álbumes descargados! Revisa las carpetas correspondientes", "success")
                self.status_var.set("🟢 Descarga completada")
                
        except Exception as e:
            self.log_message(f"Error durante la descarga múltiple: {str(e)}", "error")
        
        finally:
            self.downloading = False
            self.root.after(0, self.reset_ui)
    
    def download_single_album(self, url, espera_descarga, espera_final):
        """Descarga un álbum individual"""
        driver = None
        try:
            parsed_url = urlparse(url)
            album_name = unquote(parsed_url.path.split('/')[-1])
            
            # Crear carpeta para el álbum
            DOWNLOAD_DIR = os.path.join(os.getcwd(), album_name)
            os.makedirs(DOWNLOAD_DIR, exist_ok=True)
            self.log_message(f"Carpeta: {DOWNLOAD_DIR}")
            
            # Configurar Chrome con webdriver_manager
            chrome_options = Options()
            
            # CONFIGURACIÓN CRÍTICA PARA DESCARGAS MÚLTIPLES
            prefs = {
                "download.default_directory": DOWNLOAD_DIR,
                "download.prompt_for_download": False,
                "download.directory_upgrade": True,
                "plugins.always_open_pdf_externally": True,
                "safebrowsing.enabled": False,
                "profile.default_content_settings.popups": 0,
                "profile.content_settings.exceptions.automatic_downloads.*.setting": 1,
            }
            
            # Configuración EXTRA para múltiples descargas
            if self.descargas_multiples_var.get():
                prefs.update({
                    "profile.default_content_setting_values.automatic_downloads": 1,
                })
                
                # Argumentos adicionales para Chrome
                chrome_options.add_argument("--disable-features=DownloadBubble")
                chrome_options.add_argument("--disable-blink-features=AutomationControlled")
                chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
                chrome_options.add_experimental_option('useAutomationExtension', False)
            
            chrome_options.add_experimental_option("prefs", prefs)
            
            # Configurar posición de la ventana según el monitor
            window_position = self.get_window_position(self.monitor_var.get())
            if window_position:
                chrome_options.add_argument(window_position)
                self.log_message(f"Posicionando ventana en monitor: {self.monitor_var.get()}")
            
            # USAR WEBDRIVER_MANAGER PARA MANEJAR AUTOMÁTICAMENTE EL CHROMEDRIVER
            self.log_message("Configurando ChromeDriver...")
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            
            # Configurar el tamaño de la ventana
            driver.set_window_size(1200, 800)
            self.log_message(f"Navegador configurado - Monitor: {self.monitor_var.get()}, Múltiples descargas: {self.descargas_multiples_var.get()}")
            
            self.log_message(f"Navegando a: {url}")
            driver.get(url)
            sleep(3)
            
            # DESCARGAR TODAS LAS IMÁGENES DEL ÁLBUM
            try:
                cover_elements = driver.find_elements(By.XPATH, "//div[@class='albumImage']/a")
                total_images = len(cover_elements)
                
                if total_images > 0:
                    self.log_message(f"Encontradas {total_images} imágenes para descargar", "success")
                    
                    # Crear subcarpeta para las imágenes
                    images_dir = os.path.join(DOWNLOAD_DIR, "Artwork")
                    os.makedirs(images_dir, exist_ok=True)
                    
                    for idx, cover_element in enumerate(cover_elements, 1):
                        if not self.downloading:
                            break
                            
                        try:
                            cover_url = cover_element.get_attribute("href")
                            filename = os.path.basename(cover_url)
                            filename = unquote(filename)
                            filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
                            
                            cover_filename = os.path.join(images_dir, filename)
                            urllib.request.urlretrieve(cover_url, cover_filename)
                            self.log_message(f"Descargando imagen {idx}/{total_images}: {filename}")
                            
                            sleep(0.5)
                            
                        except Exception as e:
                            self.log_message(f"Error descargando imagen {idx}: {e}", "warning")
                            continue
                    
                    self.log_message(f"Todas las imágenes descargadas en: {images_dir}", "success")
                else:
                    self.log_message("No se encontraron imágenes para este álbum", "warning")
                    
            except Exception as e:
                self.log_message(f"Error al procesar imágenes: {e}", "error")
            
            # SOLUCIÓN DEFINITIVA - PROCESAR CADA CANCIÓN INDIVIDUALMENTE
            # Contar el número total de canciones
            song_rows = driver.find_elements(By.CSS_SELECTOR, "#songlist tr:not(:first-child)")
            if song_rows and len(song_rows) > 1:
                song_rows.pop()  # Remover última fila si existe
            
            total_songs = len(song_rows)
            self.log_message(f"Canciones encontradas: {total_songs}")
            
            # Procesar cada canción por su índice
            for song_index in range(1, total_songs + 1):
                if not self.downloading:
                    break
                    
                try:
                    # Siempre buscar elementos frescos
                    current_rows = driver.find_elements(By.CSS_SELECTOR, "#songlist tr:not(:first-child)")
                    if current_rows and len(current_rows) > 1:
                        current_rows.pop()
                    
                    if song_index <= len(current_rows):
                        current_row = current_rows[song_index - 1]
                        
                        # Obtener información de la canción actual
                        cells = current_row.find_elements(By.TAG_NAME, "td")
                        if len(cells) >= 4:
                            song_name_cell = cells[3]
                            song_name = song_name_cell.find_element(By.TAG_NAME, "a").text
                            
                            self.log_message(f"Descargando {song_index}/{total_songs}: {song_name}")
                            
                            # Buscar el botón de descarga en esta fila específica
                            download_link = current_row.find_element(By.CSS_SELECTOR, ".playlistDownloadSong a")
                            
                            # Hacer clic en el enlace de descarga
                            driver.execute_script("arguments[0].scrollIntoView(true);", download_link)
                            sleep(0.5)
                            driver.execute_script("arguments[0].click();", download_link)
                            sleep(2)
                            
                            # Esperar a que cargue la página de descarga
                            try:
                                WebDriverWait(driver, 10).until(
                                    EC.presence_of_element_located((By.XPATH, "//a[contains(@href, '.flac') or contains(@href, '.mp3')]"))
                                )
                                
                                # Intentar descargar FLAC primero
                                try:
                                    flac_link = driver.find_element(By.XPATH, "//a[contains(@href, '.flac')]")
                                    driver.execute_script("arguments[0].click();", flac_link)
                                    self.log_message(f"  → Descargando FLAC: {song_name}")
                                except:
                                    # Si no hay FLAC, descargar MP3
                                    mp3_link = driver.find_element(By.XPATH, "//a[contains(@href, '.mp3')]")
                                    #driver.execute_script("arguments[0].click();", mp3_link)
                                    mp3_link_text = mp3_link.get_attribute("href")
                                    print(mp3_link_text)

                                    path_de_la_url = urlparse(mp3_link_text).path
                                    nombre_archivo_codificado = os.path.basename(path_de_la_url)
                                    nombre_archivo = unquote(nombre_archivo_codificado)
                                    if not nombre_archivo:
                                        nombre_archivo = "descarga_predeterminada.mp3" # Usamos un nombre de respaldo

                                    ruta_completa_destino = os.path.join(DOWNLOAD_DIR, nombre_archivo)
                                    urllib.request.urlretrieve(mp3_link_text, ruta_completa_destino)

                                    self.log_message(f"  → Descargando MP3: {nombre_archivo} ")
                                
                                # Espera optimizada
                                wait_time = 1 if self.descargas_multiples_var.get() else espera_descarga
                                sleep(wait_time)
                                
                            except Exception as e:
                                self.log_message(f"  → Error en página de descarga: {e}", "warning")
                            
                            # REGRESAR a la página del álbum - ESTA ES LA CLAVE
                            driver.get(url)
                            sleep(2)  # Esperar a que cargue completamente
                            
                        else:
                            self.log_message(f"  → No se pudo procesar la fila {song_index}", "warning")
                    else:
                        self.log_message(f"  → Índice {song_index} fuera de rango", "warning")
                    
                except Exception as e:
                    self.log_message(f"Error con canción {song_index}: {str(e)}", "warning")
                    # Intentar recuperación volviendo a la página principal
                    try:
                        driver.get(url)
                        sleep(2)
                    except:
                        pass
                    continue
            
            self.log_message(f"Esperando {espera_final}s para finalizar descargas...")
            sleep(espera_final)
            
            # Mostrar resumen del álbum
            downloaded_files = [f for f in os.listdir(DOWNLOAD_DIR) if f.endswith(('.mp3', '.flac'))]
            images_files = []
            images_dir_path = os.path.join(DOWNLOAD_DIR, "Artwork")
            if os.path.exists(images_dir_path):
                images_files = os.listdir(images_dir_path)
            
            self.log_message(f"Resumen: {len(downloaded_files)} canciones + {len(images_files)} imágenes descargadas", "success")
            
            if driver:
                driver.quit()
            
        except Exception as e:
            self.log_message(f"Error con álbum: {str(e)}", "error")
            if driver:
                driver.quit()
    
    def reset_ui(self):
        """Restaura la interfaz a su estado inicial"""
        self.download_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.clear_button.config(state=tk.NORMAL)
        self.progress_var.set(0)
        self.progress_label.config(text="Listo para comenzar")
        self.status_var.set("🟢 Listo - Ingresa URLs y haz clic en Iniciar")

def main():
    root = tk.Tk()
    app = KHInsiderDownloader(root)
    root.mainloop()

if __name__ == "__main__":
    main()