// for com variavel ja declarada: soma de 1 a n e fatorial de n.
{
  int n;
  int i;
  int soma;
  int fat;
  read(n);
  soma = 0;
  fat = 1;
  for (i = 1; i <= n; i = i + 1) {
    soma = soma + i;
    fat = fat * i;
  }
  print(soma);
  print(fat);
}
