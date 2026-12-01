#include <mpi_utils.hpp>

unsigned int GEN_CONST = 48271639;

double func(double *x, int d) {
    double sum = 0.0;
    for (int i = 0; i < d; i++) {
        sum += x[i] * x[i];
    }
    return sum;
}

int main(int argc, char *argv[])
{
    int np, rk; // Число процессов и ранг текущего процесса

    MPI_Init(&argc, &argv);
    MPI_Comm_size(MPI_COMM_WORLD, &np);
    MPI_Comm_rank(MPI_COMM_WORLD, &rk);

    // проверка аргументов
    if (argc != 3) {
        if (rk == 0) // только root
            printf("Ошибка: укажите аргументы <N> <d>.\n");
        MPI_Finalize();
        return 1;
    }

    long long N = 0; // Общее число случайных точек
    int d = 0, args_ok = 1; // Размерность пространства и корректность
    double t = 0.0; // Время вычислений

    if (rk == 0) { // только на root
        t = MPI_Wtime(); // запускаем таймер
        N = atoll(argv[1]);
        d = atoi(argv[2]);
        if (N < 0 || d <= 0) { // защита от мусора в аргументах
            printf("Ошибка: N и d должны быть положительными числами.\n");
            args_ok = 0;
        }
    }

    MPI_Bcast(&args_ok, 1, MPI_INT, 0, MPI_COMM_WORLD); // завершение на всех процессах при неверном вводе
    if (!args_ok) {
        MPI_Finalize();
        return 1;
    }

    MPI_Bcast(&N, 1, MPI_LONG_LONG, 0, MPI_COMM_WORLD); // передаём параметры с root на другие процессы
    MPI_Bcast(&d, 1, MPI_INT, 0, MPI_COMM_WORLD);

    long long local_N = N / np; // выделяем часть точек каждому процессу
    if (rk == np - 1) {
        local_N = N - (np - 1) * (N / np); // остаток последнему процессу
    }

    srand(GEN_CONST + (unsigned int)rk); // инициализация генератора случайных чисел:

    double local_sum = 0.0, local_sum_sq = 0.0;    // Сумма f по локальным точкам, сумма f^2 для оценки погрешности
    double *x = (double*)malloc(d * sizeof(double));
    if (x == NULL) {
        fprintf(stderr, "Не удалось выделить память\n");
        MPI_Abort(MPI_COMM_WORLD, 1);
    }

    for (long long i = 0; i < local_N; i++) { // метод Монте-Карло (метод усреднения)
        for (int j = 0; j < d; j++) {
            x[j] = (double)rand() / ((double)RAND_MAX + 1.0); // равномерное распределение на [0,1)
        }
        double val = func(x, d);
        local_sum += val;
        local_sum_sq += val * val;
    }

    double global_sum = 0.0;
    double global_sum_sq = 0.0;

    MPI_Reduce(&local_sum, &global_sum, 1, MPI_DOUBLE, MPI_SUM, 0, MPI_COMM_WORLD); // объединяем частные суммы на root (редукция)
    MPI_Reduce(&local_sum_sq, &global_sum_sq, 1, MPI_DOUBLE, MPI_SUM, 0, MPI_COMM_WORLD);

    if (rk == 0) { // только на root
        t = MPI_Wtime() - t; // считаем затраченное время

        double integral = global_sum / (double)N; // Оценка интеграла; V^2 уходит, т.к. объём области = 1
        double mean_sq = global_sum_sq / (double)N; // Второй момент
        
        double variance = mean_sq - integral * integral; // Выборочная дисперсия f(X)

        if (variance < 0.0) variance = 0.0; // защита от отрицательного значения из-за округлений

        double error = sqrt(variance / (double)N); // Стандартная ошибка (1 сигма)

        printf("Result = %lf (analytical solution = %lf)\n", integral, (double)d / 3.0);
        printf("Error = %lf\n", error);
        printf("Time = %lf sec\n", t);
    }

    free(x);
    MPI_Finalize();
    return 0;
}