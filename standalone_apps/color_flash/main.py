from tkinter import *
from tkinter import messagebox


class MainWindow(Tk):
    def __init__(self):
        super().__init__()

        self.geometry("400x500")
        self.title("WINDOW")
        self.protocol("WM_DELETE_WINDOW", self.close_window)
        self.wm_attributes("-topmost", 1)

        self.color_dict = {
            'white': '#fff',
            "dark_blue": "#001242",
            "green": "#20FD5B",
            "blue": "#10B1F9",
            "red": "#FF004D",
            "neon_green": "#08F968",
        }

        self.add_widgets()

    def make_button(
        self,
        text='',
        foreground=None,
        background=None,
        command=None,
        row=0,
        column=0,
        padx=10,
        pady=10
    ):
        button = Button(
            self,
            text=text,
            foreground=foreground,
            background=background,
            command=command
        )

        button.grid(
            row=row,
            column=column,
            padx=padx,
            pady=pady
        )

        return button

    def add_widgets(self):

        self.make_button(
            text='dark blue',
            foreground=self.color_dict['white'],
            background=self.color_dict['dark_blue'],
            command=lambda: self.change_color(
                self.color_dict['dark_blue']
            ),
            row=0,
            column=0
        )

        self.make_button(
            text='green',
            foreground=self.color_dict['white'],
            background=self.color_dict['green'],
            command=lambda: self.change_color(
                self.color_dict['green']
            ),
            row=0,
            column=1
        )

        self.make_button(
            text='blue',
            foreground=self.color_dict['white'],
            background=self.color_dict['blue'],
            command=lambda: self.change_color(
                self.color_dict['blue']
            ),
            row=1,
            column=0
        )

        self.make_button(
            text='red',
            foreground=self.color_dict['white'],
            background=self.color_dict['red'],
            command=lambda: self.change_color(
                self.color_dict['red']
            ),
            row=1,
            column=1
        )

        self.make_button(
            text='neon green',
            foreground=self.color_dict['white'],
            background=self.color_dict['neon_green'],
            command=lambda: self.change_color(
                self.color_dict['neon_green']
            ),
            row=2,
            column=0
        )

    def close_window(self):
        if messagebox.askokcancel("Close Window", "Close Window?"):
            self.destroy()

    def change_color(self, color=''):
        self.config(background=color)


app = MainWindow()
app.mainloop()