// Demonstracao da Trilha A: le 6 numeros, ordena com bubble sort
// e imprime os numeros em ordem, a soma e quantas trocas foram feitas.
{
  int[6] v;
  int n;
  int soma;
  int trocas;
  n = 6;
  soma = 0;
  trocas = 0;

  for (int i = 0; i < n; i++) {
    read(v[i]);
    soma += v[i];
  }

  for (int i = 0; i < n - 1; i++)
    for (int j = 0; j < n - 1 - i; j++)
      if (v[j] > v[j + 1]) {
        int t;
        t = v[j];
        v[j] = v[j + 1];
        v[j + 1] = t;
        trocas++;
      }

  for (int i = 0; i < n; i++)
    print(v[i]);
  print(soma);
  print(trocas);
}
