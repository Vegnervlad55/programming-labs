import tkinter as tk
from tkinter import ttk, messagebox

class Item:
    """Деталь: масса, тип, цвет."""
    COLORS = {"Пластина": "orange", "Болт": "#e6b800", "Вал": "red"}

    def __init__(self, mass, kind="Болт"):
        self.mass = mass
        self.kind = kind
        self.color = self.COLORS.get(kind, "orange")

    @property
    def mass(self):
        return self._mass

    @mass.setter
    def mass(self, value):
        if not 0.05 <= value <= 50.0:
            raise ValueError("Масса детали должна быть в диапазоне 0.05...50 кг")
        self._mass = value

class Conveyor:
    """Конвейер: детали, позиции, счётчики."""

    def __init__(self, name="CV-1", max_speed=2.0):
        self.name = name
        self.max_speed = max_speed
        self._speed = 0.0
        self.items = []
        self.positions = []
        self.accepted = 0
        self.rejected = 0

    @property
    def speed(self):
        return self._speed
    @speed.setter
    def speed(self, value):
        if not 0.0 <= value <= self.max_speed:
            raise ValueError(f"Скорость должна быть в диапазоне 0...{self.max_speed} м/с")
        self._speed = value

    def add_item(self, item):
        self.items.append(item)
        self.positions.append(0.0)

    def accepts(self, item):
        return True

    def step(self, dt=0.1):
        for i in range(len(self.positions)):
            self.positions[i] += self._speed * dt
        while self.positions and self.positions[0] >= 1.0:
            item = self.items.pop(0)
            self.positions.pop(0)
            if self.accepts(item):
                self.accepted += 1
            else:
                self.rejected += 1

    def reset(self):
        self.items.clear()
        self.positions.clear()
        self._speed = 0.0
        self.accepted = self.rejected = 0

    def __str__(self):
        return (f"{self.name}: деталей={len(self.items)}, "
                f"v={self._speed:.1f} м/с, принято={self.accepted}, брак={self.rejected}")


class SortingConveyor(Conveyor):
    """Конвейер с отбраковкой тяжёлых деталей."""
    def __init__(self, name, max_speed=2.0, max_mass=5.0):
        super().__init__(name, max_speed)
        self.max_mass = max_mass

    def accepts(self, item):
        return item.mass <= self.max_mass

class ConveyorApp(tk.Tk):
    """Окно приложения: только интерфейс, логика — в модели."""
    BELT_L, BELT_R = 20, 500
    SIZE = 560
    DT = 0.1

    def __init__(self, conveyor):
        super().__init__()
        self.title("Панель управления конвейером")
        self.resizable(False, False)
        self.conveyor = conveyor
        self.running = False
        self.info = tk.StringVar()
        self.speed_var = tk.DoubleVar(value=0.0)
        self.mass_var = tk.StringVar(value="2.0")
        self.kind_var = tk.StringVar(value="Болт")
        self._build_widgets()
        self._redraw()
        self.after(int(self.DT * 1000), self._tick)

    def _build_widgets(self):
        self.canvas = tk.Canvas(self, width=self.SIZE, height=200, bg="white")
        self.canvas.grid(row=0, column=0, padx=5, pady=5)

        p = ttk.LabelFrame(self, text="Управление")
        p.grid(row=0, column=1, sticky="n", padx=5, pady=5)

        ttk.Label(p, text="Скорость, м/с:").pack(anchor="w")
        ttk.Scale(p, from_=0.0, to=self.conveyor.max_speed,
                  variable=self.speed_var, command=self._on_speed).pack(fill="x", pady=3)

        ttk.Label(p, text="Тип детали:").pack(anchor="w", pady=(8, 0))
        ttk.Combobox(p, textvariable=self.kind_var, state="readonly",
                     values=list(Item.COLORS)).pack(fill="x", pady=3)

        ttk.Label(p, text="Масса детали, кг:").pack(anchor="w", pady=(8, 0))
        ttk.Entry(p, textvariable=self.mass_var).pack(fill="x", pady=3)

        ttk.Button(p, text="Добавить деталь", command=self._add_item).pack(fill="x", pady=2)
        ttk.Button(p, text="Старт / Стоп", command=self._toggle).pack(fill="x", pady=2)
        ttk.Button(p, text="Сброс", command=self._reset).pack(fill="x", pady=2)

        ttk.Label(p, text="Загрузка ленты:").pack(anchor="w", pady=(8, 0))
        self.bar = ttk.Progressbar(p, maximum=10, length=140)
        self.bar.pack(fill="x")

        ttk.Label(self, textvariable=self.info).grid(row=1, column=0, columnspan=2)

    def _on_speed(self, value):
        try:
            self.conveyor.speed = float(value)
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))

    def _add_item(self):
        try:
            self.conveyor.add_item(Item(float(self.mass_var.get()), self.kind_var.get()))
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))

    def _toggle(self):
        self.running = not self.running

    def _reset(self):
        self.running = False
        self.conveyor.reset()
        self.speed_var.set(0.0)
        self._redraw()

    def _tick(self):
        if self.running:
            self.conveyor.step(self.DT)
            self._redraw()
        self.after(int(self.DT * 1000), self._tick)

    def _redraw(self):
        cv = self.canvas
        cv.delete("all")
        cv.create_rectangle(self.BELT_L, 100, self.BELT_R, 120, fill="#ccc")
        width = self.BELT_R - self.BELT_L
        for item, pos in zip(self.conveyor.items, self.conveyor.positions):
            x = self.BELT_L + width * min(pos, 1.0)
            cv.create_oval(x - 8, 92, x + 8, 108, fill=item.color, outline="black")
        self.bar["value"] = min(len(self.conveyor.items), 10)
        self.info.set(str(self.conveyor))


def main():
    app = ConveyorApp(SortingConveyor("SCV-1", max_speed=2.0, max_mass=5.0))
    app.mainloop()

if __name__ == "__main__":
    main()