// Casos de borda do for:
//  - passo indireto (#p += 2, a variavel de controle e alterada via ponteiro);
//  - break no laco interno sai so dele;
//  - corpo terminado em if: o rotulo de saida do if cai no passo colado.
{
  int k;
  int # p;
  int s;
  int t;
  p = &k;
  s = 0;
  for (k = 0; k < 5; #p += 2)
    s++;
  t = 0;
  for (int i = 0; i < 4; i++)
    for (int j = 0; j < 4; j++) {
      if (j == 2) break;
      t += 1;
    }
  print(s);
  print(k);
  print(t);
}
