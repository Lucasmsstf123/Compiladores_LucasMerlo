// Escrita e leitura atraves de ponteiro, e ponteiro para registro.
{
  int x;
  int # p;
  record { int a; int b; } r;
  record { int a; int b; } # q;
  p = &x;
  #p = 42;
  print(x);
  print(#p + 1);
  q = &r;
  #q.a = 3;
  #q.b = #q.a * 10;
  print(r.a + r.b);
}
