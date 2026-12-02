// break dentro de for: sai do laco sem executar o passo.
// Primeiro divisor de n maior que 1; passo e init vazios.
{
  int n;
  int d;
  read(n);
  d = 2;
  for (; d < n; ) {
    if (n - (n / d) * d == 0) break;
    d++;
  }
  print(d);
}
