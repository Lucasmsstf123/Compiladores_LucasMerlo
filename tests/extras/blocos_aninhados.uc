// Variaveis em blocos internos e irmaos: o endereco de cada uma tem de
// coincidir com a posicao que o AMEM reservou na pilha do MEPA.
{
  int[5] v;
  int i;
  int s;
  i = 0;
  while (i < 5) {
    v[i] = i * i;
    i = i + 1;
  }
  {
    int t;
    t = 100;
    s = t;
  }
  {
    int u;
    u = 0;
    i = 0;
    while (i < 5) {
      u = u + v[i];
      i = i + 1;
    }
    s = s + u;
  }
  print(s);
}
