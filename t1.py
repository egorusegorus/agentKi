import tkinter as tk

root = tk.Tk()
root.title("Hello Tkinter")

def klik_verbinden():
    host = entry1.get()
    port = entry2.get()
    print("Verbinden mit:", host, port)  # na razie tylko wypisuje w konsoli

def klik_ausgang():
    root.destroy()  # eleganckie zakończenie aplikacji Tkinter

label1 = tk.Label(root, text="Hostadresse:", font=("Arial", 16, "bold"))
entry1 = tk.Entry(root)

label2 = tk.Label(root, text="Port:", font=("Arial", 16, "bold"))
entry2 = tk.Entry(root)

btn1 = tk.Button(root, text="Verbinden mit KI", command=klik_verbinden)
btn2 = tk.Button(root, text="Ausgang", command=klik_ausgang)

label1.pack(padx=5, pady=2)
entry1.pack(padx=5, pady=2)

label2.pack(padx=5, pady=2)
entry2.pack(padx=5, pady=2)

btn1.pack(padx=5, pady=2)
btn2.pack(padx=5, pady=2)

root.mainloop()
