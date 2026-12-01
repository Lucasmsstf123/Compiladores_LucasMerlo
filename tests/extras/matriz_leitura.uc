// read() direto num elemento de matriz; soma da diagonal de int[3][3].
{
  int[3][3] m;
  int i;
  int d;
  i = 0;
  while (i < 3) {
    read(m[i][i]);
    i = i + 1;
  }
  d = 0;
  i = 0;
  do {
    d = d + m[i][i];
    i = i + 1;
  } while (i < 3);
  print(d);
}
