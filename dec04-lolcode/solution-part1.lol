HAI 1.3
  BTW DAY 4 PART 1: HOW SHORT CAN EACH KOLOR KODE BE?
  BTW A KODE FITZ A PERJOD p WEN ALL TEH LETTRZ AT i, i+p, i+2p... AGREE
  BTW (? IZ A JOKR AN AGREEZ WIF EVRYTHIN). TEH ANSWR IZ TEH SMALLEST p.
  CAN HAS STRING?

  BTW DOEZ KODE (LONG n) FIT INTO A LOOP OF p LETTRZ?
  HOW IZ I fitz YR kode AN YR n AN YR p
    I HAS A i
    I HAS A kolor
    I HAS A letr
    IM IN YR residoo UPPIN YR r TIL BOTH SAEM r AN p
      kolor R "?"
      i R r
      IM IN YR walk
        BOTH SAEM i AN BIGGR OF i AN n, O RLY?
          YA RLY, GTFO
        OIC
        letr R I IZ STRING'Z AT YR kode AN YR i MKAY
        DIFFRINT letr AN "?", O RLY?
          YA RLY
            BOTH SAEM kolor AN "?", O RLY?
              YA RLY, kolor R letr
              NO WAI
                DIFFRINT kolor AN letr, O RLY?
                  YA RLY, FOUND YR FAIL
                OIC
            OIC
        OIC
        i R SUM OF i AN p
      IM OUTTA YR walk
    IM OUTTA YR residoo
    FOUND YR WIN
  IF U SAY SO

  BTW TEH SHORTEST LOOP DAT FITZ (p = n ALWAYZ FITZ, SO WE STOP)
  HOW IZ I shortest YR kode
    I HAS A n ITZ I IZ STRING'Z LEN YR kode MKAY
    I HAS A p ITZ 1
    IM IN YR tryin
      BOTH SAEM p AN BIGGR OF p AN n, O RLY?
        YA RLY, FOUND YR n
      OIC
      I IZ fitz YR kode AN YR n AN YR p MKAY, O RLY?
        YA RLY, FOUND YR p
      OIC
      p R SUM OF p AN 1
    IM OUTTA YR tryin
  IF U SAY SO

  I HAS A total ITZ 0
  I HAS A line
  IM IN YR readin
    GIMMEH line
    BOTH SAEM line AN "", O RLY?
      YA RLY, GTFO
    OIC
    total R SUM OF total AN I IZ shortest YR line MKAY
  IM OUTTA YR readin
  VISIBLE total
KTHXBYE
