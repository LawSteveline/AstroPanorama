"""Windows entry point for importing a panorama from the SD card."""
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox
from aufnahme_import import import_group

def main():
    root=tk.Tk()
    root.withdraw()
    try:
        log=filedialog.askopenfilename(title='Aufnahmeprotokoll vom Pi auswählen',
                                       filetypes=[('Panorama-Protokoll','*.json')])
        if not log:
            return
        card=filedialog.askdirectory(title='DCIM-Ordner auf der Kamerakarte auswählen')
        if not card:
            return
        target=Path(__file__).resolve().parents[1]/'Bilder'/'Pi'
        print('Kopiere und prüfe Kameradateien …',flush=True)
        dst,n,cols,status=import_group(Path(log),Path(card),target)
        messagebox.showinfo('Import abgeschlossen',f'{status}\n{n} Bilder · {cols} Rasterspalten\n\nOrdner für Panorama Studio\n{dst}')
    except (OSError,ValueError,TypeError,KeyError) as exc:
        messagebox.showerror('Import fehlgeschlagen',str(exc))
    finally:
        root.destroy()

if __name__=='__main__':
    main()
