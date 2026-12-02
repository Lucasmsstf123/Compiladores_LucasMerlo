// +=, -=, *=, /=, ++ e -- em variavel, elemento de arranjo,
// campo de registro e destino de ponteiro.
{
  int x;
  int[3] a;
  record { int c; } r;
  int # p;
  x = 10;
  x += 5;
  x -= 3;
  x *= 4;
  x /= 6;
  print(x);
  a[1] = 7;
  a[1] += a[1] * 2;
  a[1]++;
  print(a[1]);
  r.c = 100;
  r.c -= 1;
  r.c--;
  print(r.c);
  p = &x;
  #p *= 3;
  print(x);
}
