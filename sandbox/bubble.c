#include <stdio.h>

void bubbleSort(int arr[], int n) {
    for (int i = 0; i < n - 1; ++i)
        for (int j = 0; j < n - i - 1; ++j)
            if (arr[j] > arr[j + 1]) {
                int tmp = arr[j];
                arr[j] = arr[j + 1];
                arr[j + 1] = tmp;
            }
}

int main(void) {
    int data[] = {1, 0, 5, 2, 4};
    int n = sizeof(data) / sizeof(data[0]);
    bubbleSort(data, n);
    for (int i = 0; i < n; ++i)
        printf("%d ", data[i]);
    puts("");
    return 0;
}