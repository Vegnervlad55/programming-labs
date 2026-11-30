import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
from scipy.optimize import minimize_scalar

# ============================================================
# 1. ПАРАМЕТРЫ СИСТЕМЫ И ФУНКЦИЯ ТОКА
# ============================================================
# Теплофизические параметры сервопривода
C_th   = 45.0    # Теплоемкость обмотки, Дж/°C
R_th   = 1.8     # Тепловое сопротивление, °C/Вт
R      = 2.4     # Электрическое сопротивление обмотки, Ом
T_amb  = 22.0    # Температура окружающей среды, °C
T_crit = 65.0    # Аварийный порог температуры, °C

# Начальные условия и временной интервал
T0     = 22.0
t_span = (0.0, 100.0)
t_eval = np.linspace(t_span[0], t_span[1], 2000)  # Плотная сетка для графиков

def current_I(t):
    """Функция тока нагрузки (меандр): 4.5 А (0-20с), 0.5 А (20-50с)."""
    return 4.5 if (t % 50.0) < 20.0 else 0.5

# ============================================================
# 2. ЧИСЛЕННОЕ РЕШЕНИЕ ОДУ (scipy.integrate.solve_ivp)
# ============================================================
def thermal_dynamics(t, state):
    """Правая часть ОДУ: C_th * dT/dt = I^2 * R - (T - T_amb) / R_th"""
    T = state[0]
    I = current_I(t)
    dT_dt = (I**2 * R - (T - T_amb) / R_th) / C_th
    return [dT_dt]

# Интегрирование системы методом RK45
sol = solve_ivp(
    thermal_dynamics, t_span, [T0], 
    t_eval=t_eval, method='RK45', rtol=1e-8, atol=1e-10
)

t, T = sol.t, sol.y[0]
print(f"Интегрирование завершено. Конечная температура: {T[-1]:.2f} °C")

# ============================================================
# 3. АНАЛИЗ РЕЗУЛЬТАТОВ И ПОИСК МАКСИМУМА
# ============================================================
# Находим индекс максимальной температуры в массиве
idx_max = np.argmax(T)
T_max, t_Tmax = T[idx_max], t[idx_max]

# Проверяем, превышен ли критический порог
if T_max >= T_crit:
    idx_crit = np.where(T >= T_crit)[0]
    t_crit = t[idx_crit[0]]
    print(f"ВНИМАНИЕ: Порог {T_crit} °C превышен в момент t = {t_crit:.2f} с")
else:
    t_crit = None
    print(f"Максимальная температура T_max = {T_max:.2f} °C при t = {t_Tmax:.2f} с")
    print(f"Аварийный порог {T_crit} °C не достигнут.")

# Уточнение времени максимума с помощью оптимизации
def negative_temperature(t_scalar):
    """Вспомогательная функция для поиска максимума."""
    s = solve_ivp(thermal_dynamics, (0, t_scalar), [T0], method='RK45')
    return -s.y[0][-1]

res_opt = minimize_scalar(
    negative_temperature, bounds=(t_Tmax - 2.0, t_Tmax + 2.0), method='bounded'
)
print(f"Уточнённый максимум: T_max = {-res_opt.fun:.4f} °C при t = {res_opt.x:.4f} с")

# ============================================================
# 4. ГРАФИЧЕСКАЯ ВИЗУАЛИЗАЦИЯ (Matplotlib)
# ============================================================
fig, ax1 = plt.subplots(figsize=(12, 6))

# График 1: Температура (левая ось Y)
ax1.plot(t, T, 'r-', linewidth=2, label=r'$T(t)$, °C')
ax1.axhline(T_amb, color='green', linestyle='--', label=f'$T_{{amb}}={T_amb}$ °C')
ax1.axhline(T_crit, color='magenta', linestyle='--', label=f'$T_{{crit}}={T_crit}$ °C')
ax1.plot(t_Tmax, T_max, 'ko', markersize=8, label=f'$T_{{max}}={T_max:.2f}$ °C')

if t_crit is not None:
    ax1.plot(t_crit, T_crit, 'b^', markersize=10, label=f'$t_{{crit}}={t_crit:.2f}$ с')

ax1.set_xlabel('Время $t$, с', fontsize=11)
ax1.set_ylabel('Температура $T$, °C', color='r', fontsize=11)
ax1.tick_params(axis='y', labelcolor='r')
ax1.grid(True, linestyle='--', alpha=0.6)

# График 2: Ток нагрузки (правая ось Y)
ax2 = ax1.twinx()
I_values = [current_I(ti) for ti in t]
ax2.step(t, I_values, 'b-', where='post', linewidth=1.5, alpha=0.7, label='$I(t)$, А')
ax2.set_ylabel('Ток $I$, А', color='b', fontsize=11)
ax2.tick_params(axis='y', labelcolor='b')

# Объединяем легенды с обеих осей в одну
lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper right', fontsize=9)

plt.title('Тепловой режим сервопривода при циклической нагрузке', fontsize=13)
plt.tight_layout()
plt.show()