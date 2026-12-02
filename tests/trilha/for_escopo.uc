// for (int i = ...): a variavel de controle so existe dentro do laco.
// Dois lacos irmaos reutilizam o mesmo endereco; o laco interno sombreia i.
{
  int total;
  int i;
  i = 1000;
  total = 0;
  for (int i = 0; i < 3; i++)
    for (int j = 0; j < 4; j++)
      total += 1;
  for (int k = 10; k > 0; k -= 3)
    total += k;
  print(total);
  print(i);
}
