# HPC_2

`CTRL + SHIFT + B` - build using tasks.json

`mpirun -n <n> ./<program>.o` - запуск программы `program` с `n` процессами

Пример запуска `mpi_complex_main.cpp` с 100 000 точками и размерностью 10 000:

`mpirun -n 1 ./mpi_complex_main.o 100000 10000`