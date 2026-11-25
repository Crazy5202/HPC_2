import matplotlib.pyplot as plt

# Данные
x = []

y_mpi_1 = []
y_mpi_2 = []
y_mpi_4 = []

# Создаем график
plt.plot(x, y_mpi_1, marker='o', linestyle='-', color='r', label = '1 поток')
plt.plot(x, y_mpi_2, marker='o', linestyle='-', color='b', label = '2 потока')
plt.plot(x, y_mpi_4, marker='o', linestyle='-', color='g', label = '4 потока')

# Настройки осей и заголовок
plt.xlabel('')
plt.ylabel('Время выполнения, с')

plt.grid(True, which="both", ls="-", alpha=0.2)

plt.legend()

# Отображаем график
plt.show()