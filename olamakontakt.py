import tkinter as tk

root = tk.Tk()
root.title("Hello Tkinter")

label = tk.Label(root, text="Cześć z Tkintera na Ubuntu!")
label.pack(padx=20, pady=20)
root.mainloop()