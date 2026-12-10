"""Práctica SENATI: evaluación visual de EPP. Ejecutar junto a best.pt."""
import csv
import os
import shutil
from tkinter import filedialog
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from datetime import datetime, timezone, timedelta
from uuid import uuid4

import cv2
from PIL import Image, ImageTk
from ultralytics import YOLO

BASE = Path(__file__).resolve().parent
CLASES = {'CASCO':'Casco', 'PROTECCION_AUDITIVA':'Protección auditiva',
          'LENTES':'Lentes', 'GUANTES':'Guantes', 'MAMELUCO':'Mameluco',
          'BOTAS':'Calzado de seguridad'}
PERU = timezone(timedelta(hours=-5))
CAMARA = 0
REGISTRO = BASE / "reportes" / "registro_epp.csv"


def estado(valor):
    if valor is not None and valor >= .60:
        return 'Aceptable', '#15803d'
    if valor is not None and valor >= .40:
        return 'Por revisar', '#a16207'
    return 'No confirmado', '#b91c1c'


class Sistema:
    def __init__(self, root):
        self.root = root
        self.stop = threading.Event()
        self.cola = queue.Queue(maxsize=1)
        self.actual = None
        self.min_tiempo = time.monotonic()
        self.registrado = False
        self.nombre = tk.StringVar()
        self.mensaje = tk.StringVar(value='Cargando modelo y cámara…')
        self.requeridos = {}
        self.filas = {}
        root.title('SENATI | Verificación visual de EPP')
        root.geometry('1120x780')
        root.minsize(850, 600)
        root.configure(bg='#eef2f7')
        style = ttk.Style(root)
        style.theme_use('clam')
        style.configure('TButton', padding=8)
        tk.Label(root, text='CONTROL DE EPP', bg='#12345b', fg='white',
                 font=('Segoe UI', 22, 'bold'), pady=15).pack(fill='x')
        cuerpo = ttk.Frame(root, padding=14)
        cuerpo.pack(fill='both', expand=True)
        cuerpo.columnconfigure(0, weight=1)
        cuerpo.rowconfigure(0, weight=1)
        izq = ttk.Frame(cuerpo)
        izq.grid(row=0, column=0, sticky='nsew', padx=(0,14))
        self.video = tk.Label(izq, bg='#182333', fg='white', text='Esperando cámara…')
        self.video.pack(fill='both', expand=True)
        ttk.Label(izq, text='Encuadre a una sola persona de cuerpo completo.').pack(pady=8)
        der = ttk.Frame(cuerpo, padding=8)
        der.grid(row=0, column=1, sticky='ns')
        ttk.Label(der, text='Apellidos y nombres').pack(anchor='w')
        self.entrada = ttk.Entry(der, textvariable=self.nombre, width=42)
        self.entrada.pack(fill='x', pady=(4,12))
        tabla = ttk.Frame(der)
        tabla.pack(fill='x')
        for j, texto in enumerate(('Requerido / EPP','Confianza','Estado')):
            ttk.Label(tabla, text=texto, font=('Segoe UI',10,'bold')).grid(row=0,column=j,padx=5,pady=8)
        for i,(clave, etiqueta) in enumerate(CLASES.items(),1):
            var = tk.BooleanVar(value=True)
            self.requeridos[clave] = var
            ttk.Checkbutton(tabla,text=etiqueta,variable=var,command=self.refrescar).grid(row=i,column=0,sticky='w',pady=8)
            conf = ttk.Label(tabla,text='—',width=10,anchor='center')
            conf.grid(row=i,column=1)
            res = tk.Label(tabla,text='Sin lectura',width=15,anchor='w')
            res.grid(row=i,column=2)
            self.filas[clave]=(conf,res)
        self.fecha_label = ttk.Label(der, text='Fecha de captura: —')
        self.fecha_label.pack(fill='x', pady=(6,0))
        self.resumen = ttk.Label(der,text='Sin evaluación',wraplength=370)
        self.resumen.pack(fill='x',pady=12)
        self.guardar = ttk.Button(der,text='Capturar y registrar evaluación',command=self.registrar,state='disabled')
        self.guardar.pack(fill='x',pady=4)
        ttk.Button(der,text='Nueva evaluación',command=self.nueva).pack(fill='x',pady=4)
        self.contador = ttk.Label(der, text='')
        self.contador.pack(fill='x', pady=(6,2))
        ttk.Button(der,text='Abrir registro general',command=self.abrir_registro).pack(fill='x',pady=3)
        ttk.Button(der,text='Exportar reporte CSV / Excel',command=self.exportar).pack(fill='x',pady=3)
        self.actualizar_contador()
        ttk.Label(der,text='60 % o más: aceptable | 40–59.9 %: revisar\nMenos de 40 %: no confirmado',wraplength=370).pack(pady=10)
        ttk.Label(der,text='La autorización de ingreso corresponde al instructor.',wraplength=370).pack()
        ttk.Label(root,textvariable=self.mensaje,padding=8).pack(fill='x')
        root.protocol('WM_DELETE_WINDOW',self.cerrar)
        threading.Thread(target=self.detectar,daemon=True).start()
        root.after(50,self.actualizar)

    def publicar(self, dato):
        try:
            self.cola.get_nowait()
        except queue.Empty:
            pass
        self.cola.put_nowait(dato)

    def detectar(self):
        cap = None
        try:
            modelo = YOLO(str(BASE/'best.pt'))
            if set(modelo.names.values()) != set(CLASES):
                raise ValueError(f'Clases inesperadas: {modelo.names}')
            cap = cv2.VideoCapture(CAMARA)
            if not cap.isOpened():
                raise RuntimeError('No se pudo abrir la cámara. Cierre otras aplicaciones o cambie CAMARA a 1.')
            while not self.stop.is_set():
                ok, frame = cap.read()
                if not ok:
                    raise RuntimeError('No se pudo leer la cámara.')
                instante = time.monotonic()
                fecha_frame = datetime.now(PERU)
                r = modelo.predict(frame, imgsz=640, conf=.25, verbose=False)[0]
                valores = dict.fromkeys(CLASES)
                for caja in r.boxes:
                    clave = r.names[int(caja.cls.item())]
                    v = float(caja.conf.item())
                    if valores[clave] is None or v > valores[clave]:
                        valores[clave] = v
                self.publicar(('frame',instante,r.plot(),valores,fecha_frame))
        except Exception as exc:
            self.publicar(('error',str(exc)))
        finally:
            if cap is not None:
                cap.release()

    def actualizar(self):
        try:
            dato = self.cola.get_nowait()
            if dato[0]=='error':
                self.actual = None
                self.mensaje.set(dato[1])
            elif not self.registrado and dato[1]>=self.min_tiempo:
                self.actual = dato
                self.mensaje.set('Cámara activa · resultados de la imagen actual')
                imagen = Image.fromarray(cv2.cvtColor(dato[2],cv2.COLOR_BGR2RGB))
                imagen.thumbnail((max(300,self.video.winfo_width()),max(220,self.video.winfo_height())))
                self.foto = ImageTk.PhotoImage(imagen)
                self.video.configure(image=self.foto,text='')
        except queue.Empty:
            pass
        if not self.registrado and self.actual and time.monotonic()-self.actual[1]>5:
            self.actual=None
            self.mensaje.set('Esperando una imagen reciente…')
        self.refrescar()
        self.root.after(60,self.actualizar)

    def refrescar(self):
        valores = self.actual[3] if self.actual else dict.fromkeys(CLASES)
        requeridos = [k for k,v in self.requeridos.items() if v.get()]
        aceptables = sum(estado(valores[k])[0]=='Aceptable' for k in requeridos)
        for k,(conf,res) in self.filas.items():
            v=valores[k]
            conf.configure(text='—' if v is None else f'{v*100:.1f}%')
            texto,color = estado(v) if self.actual else ('Sin lectura','#64748b')
            if k not in requeridos:
                texto,color='No requerido','#64748b'
            res.configure(text=texto,fg=color)
        self.resumen.configure(text=f'EPP aceptables: {aceptables}/{len(requeridos)} · '+('Detección completa; revisar colocación' if requeridos and aceptables==len(requeridos) else 'Revisión pendiente'))
        self.guardar.configure(state='normal' if self.actual and requeridos and not self.registrado else 'disabled')

    def registrar(self):
        nombre=self.nombre.get().strip()
        if not nombre:
            messagebox.showwarning('Datos requeridos','Ingrese apellidos y nombres.')
            return
        if not self.actual or self.registrado or time.monotonic()-self.actual[1]>5:
            return
        _,_,frame,valores,ahora=self.actual
        requeridos={k:v.get() for k,v in self.requeridos.items()}
        if not any(requeridos.values()):
            return
        if not messagebox.askyesno('Confirmar evaluación','¿La imagen muestra únicamente a la persona registrada, de cuerpo completo, y tiene autorización para guardar la evidencia?'):
            return
        ident=ahora.strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]
        carpeta=BASE/'reportes'
        evidencia=carpeta/'capturas'/f'{ident}.jpg'
        archivo=REGISTRO
        try:
            evidencia.parent.mkdir(parents=True,exist_ok=True)
            ok,buffer=cv2.imencode('.jpg',frame)
            if not ok:
                raise OSError('No se pudo codificar la captura')
            evidencia.write_bytes(buffer.tobytes())
            fila=[ident,ahora.isoformat(timespec='seconds'),nombre]
            cab=['ID','Fecha y hora','Apellidos y nombres']
            for k in CLASES:
                cab.extend([k+'_requerido',k+'_confianza_pct',k+'_estado'])
                fila.extend(['Sí' if requeridos[k] else 'No', '' if valores[k] is None else f'{valores[k]*100:.1f}'.replace('.',','), estado(valores[k])[0] if requeridos[k] else 'No requerido'])
            total=sum(requeridos.values())
            acept=sum(requeridos[k] and estado(valores[k])[0]=='Aceptable' for k in CLASES)
            cab.extend(['Aceptables','Requeridos','Resultado','Evidencia'])
            fila.extend([acept,total,'Detección completa; revisión humana pendiente' if acept==total else 'Revisión pendiente',str(evidencia.relative_to(BASE))])
            # Evitar que Excel interprete el nombre como fórmula.
            if nombre.startswith(('=','+','-','@','\t','\r')):
                fila[2]="'"+nombre
            nuevo=not archivo.exists() or archivo.stat().st_size==0
            with archivo.open('a',encoding='utf-8-sig',newline='') as f:
                writer=csv.writer(f,delimiter=';')
                if nuevo: writer.writerow(cab)
                writer.writerow(fila)
        except OSError as exc:
            messagebox.showerror('Error al guardar',str(exc)+'\nSi el CSV está abierto en Excel, ciérrelo e intente nuevamente.')
            return
        self.fecha_label.configure(text='Fecha de captura: '+ahora.strftime('%d/%m/%Y %H:%M:%S'))
        self.registrado=True
        self.entrada.configure(state='disabled')
        for widget in self.root.winfo_children():
            self.bloquear_checks(widget,True)
        self.refrescar()
        self.mensaje.set('Evaluación guardada. Pulse Nueva evaluación para continuar.')
        self.actualizar_contador()
        messagebox.showinfo('Evaluación registrada','Registro agregado al CSV general. Pulse Nueva evaluación para registrar otra persona.')

    def actualizar_contador(self):
        try:
            cantidad = 0
            if REGISTRO.exists():
                with REGISTRO.open(encoding='utf-8-sig', newline='') as f:
                    cantidad = sum(1 for fila in csv.DictReader(f, delimiter=';') if fila.get('ID'))
            self.contador.configure(text=f'Evaluaciones registradas: {cantidad}')
        except (OSError, UnicodeError, csv.Error):
            self.contador.configure(text='No se pudo leer el registro')

    def abrir_registro(self):
        if not REGISTRO.exists():
            messagebox.showinfo('Registro general','Todavía no hay evaluaciones.')
            return
        try:
            os.startfile(str(REGISTRO))
        except OSError as exc:
            messagebox.showerror('No se pudo abrir',str(exc))

    def exportar(self):
        if not REGISTRO.exists():
            messagebox.showinfo('Reporte final','Primero registre una evaluación.')
            return
        destino = filedialog.asksaveasfilename(defaultextension='.csv',
            initialfile='Reporte_EPP_'+datetime.now(PERU).strftime('%Y-%m-%d')+'.csv',
            filetypes=[('Archivo CSV','*.csv'), ('Libro Excel','*.xlsx')])
        if not destino:
            return
        try:
            if Path(destino).suffix.lower() == '.xlsx':
                try:
                    from openpyxl import Workbook
                except ImportError:
                    messagebox.showerror('Excel', 'Instale openpyxl: python -m pip install openpyxl')
                    return
                libro = Workbook()
                hoja = libro.active
                hoja.title = 'Evaluaciones EPP'
                with REGISTRO.open(encoding='utf-8-sig', newline='') as f:
                    for fila in csv.reader(f, delimiter=';'):
                        hoja.append(fila)
                        for celda in hoja[hoja.max_row]:
                            celda.data_type = 's'
                hoja.freeze_panes = 'D2'
                hoja.auto_filter.ref = hoja.dimensions
                hoja.column_dimensions['A'].width = 30
                hoja.column_dimensions['B'].width = 30
                hoja.column_dimensions['C'].width = 32
                libro.save(destino)
            elif Path(destino).resolve() != REGISTRO.resolve():
                shutil.copyfile(REGISTRO,destino)
            messagebox.showinfo('Reporte final','Reporte exportado correctamente. Las fotografías originales permanecen en reportes/capturas.')
        except OSError as exc:
            messagebox.showerror('Error al exportar',str(exc))

    def bloquear_checks(self,widget,bloquear):
        if isinstance(widget,ttk.Checkbutton):
            widget.configure(state='disabled' if bloquear else 'normal')
        for hijo in widget.winfo_children():
            self.bloquear_checks(hijo,bloquear)

    def nueva(self):
        self.actual=None
        self.min_tiempo=time.monotonic()
        self.registrado=False
        self.entrada.configure(state='normal')
        self.nombre.set('')
        self.fecha_label.configure(text='Fecha de captura: —')
        self.bloquear_checks(self.root,False)
        self.video.configure(image='',text='Esperando nueva imagen…')
        self.refrescar()
        self.entrada.focus_set()

    def cerrar(self):
        self.stop.set()
        self.root.destroy()


if __name__=='__main__':
    root=tk.Tk()
    Sistema(root)
    root.mainloop()
