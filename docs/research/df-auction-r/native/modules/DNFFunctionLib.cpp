/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x806b13c
// Name: Char2Hex
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:36
// Evidence: ev_38e4d20a71c87108850a5d3cb765b9c1f3af7ff4df00111441107fedf21b0c64
void Char2Hex(uchar ch,char *szHex)

{
  *szHex = Char2Hex::lexical_block_0::saucHex[(int)(uint)ch >> 4];
  szHex[1] = Char2Hex::lexical_block_0::saucHex[ch & 0xf];
  szHex[2] = '\0';
  return;
}

// Address: 0x806b17e
// Name: Hex2Char
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:45
// Evidence: ev_f52c60fc35ec8c8c4b4d91a204ed73116f9b91e60e58a5b4a756243d86a54856
bool Hex2Char(char *szHex,uchar *rch)

{
  char *pcVar1;
  
  if ((*szHex < '0') || ('9' < *szHex)) {
    if ((*szHex < 'a') || ('f' < *szHex)) {
      return false;
    }
    *rch = *szHex + 0xa9;
  }
  else {
    *rch = *szHex + 0xd0;
  }
  pcVar1 = szHex + 1;
  if ((*pcVar1 < '0') || ('9' < *pcVar1)) {
    if ((*pcVar1 < 'a') || ('f' < *pcVar1)) {
      return false;
    }
    *rch = *rch << 4;
    *rch = *rch + *pcVar1 + 0xa9;
  }
  else {
    *rch = *rch << 4;
    *rch = *rch + *pcVar1 + 0xd0;
  }
  return true;
}

// Address: 0x806b25f
// Name: DNFFLib::Binary2Hex
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:66
// Evidence: ev_ba5458a792f0716fd65b7b2908ac59f056fc28ab258385389cd8448ef3744c48
void DNFFLib::Binary2Hex(uchar *pucBinStr,int iBinSize,char *pszHexStr)

{
  char local_17 [3];
  int local_14;
  uchar *local_10;
  
                    /* Unresolved local var: int i@[???]
                       Unresolved local var: char[3] szHex@[???]
                       Unresolved local var: uchar * pucBinStr1@[???] */
  local_10 = pucBinStr;
  *pszHexStr = '\0';
  for (local_14 = 0; local_14 < iBinSize; local_14 = local_14 + 1) {
    Char2Hex(*local_10,local_17);
    strcat(pszHexStr,local_17);
    local_10 = local_10 + 1;
  }
  return;
}

// Address: 0x806b2bb
// Name: DNFFLib::Hex2Binary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:80
// Evidence: ev_f61810aa74b92c16b39a031d2e43f8188f7f0e5f25cbdb34ebf441bbd6e5346c
bool DNFFLib::Hex2Binary(char *pszHexStr,uchar *pucBinStr,int iBinSize)

{
  bool bVar1;
  uchar local_9;
  int local_8;
  
                    /* Unresolved local var: int i@[???]
                       Unresolved local var: uchar ch@[???] */
  local_8 = 0;
  while( true ) {
    if (iBinSize <= local_8) {
      return true;
    }
    bVar1 = Hex2Char(pszHexStr,&local_9);
    if (!bVar1) break;
    *pucBinStr = local_9;
    local_8 = local_8 + 1;
    pszHexStr = pszHexStr + 2;
    pucBinStr = pucBinStr + 1;
  }
  return false;
}

// Address: 0x806b313
// Name: DNFFLib::PrintTextFile
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:100
// Evidence: ev_c984f729bdb6924d9100c6ab6b59ccf26a0933eb106c3a88e6766b8edd140303
void DNFFLib::PrintTextFile(char *szOpenFileName,char *szText)

{
  FILE *__stream;
  
                    /* Unresolved local var: FILE * fpStream@[???] */
  __stream = fopen(szOpenFileName,"a");
  if (__stream != (FILE *)0x0) {
    fprintf(__stream,szText);
    fclose(__stream);
  }
  return;
}

// Address: 0x806b354
// Name: DNFFLib::fPrintTextFile
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:119
// Evidence: ev_2d8bf4941b38604fea127d4149a3ae488a7bfce29790f19a926428bff856bd94
void DNFFLib::fPrintTextFile(char *szOpenFileName,char *format,...)

{
  char local_1010 [4096];
  undefined1 *local_10;
  
                    /* Unresolved local var: char[4096] szInfoline@[???]
                       Unresolved local var: va_list args@[???] */
  memset(local_1010,0,0x1000);
  local_10 = &stack0x0000000c;
  vsprintf(local_1010,format,local_10);
  PrintTextFile(szOpenFileName,local_1010);
  return;
}

// Address: 0x806b3b4
// Name: DNFFLib::ExplodeString
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:157
// Evidence: ev_47a9b6e1d6b732b0c07d893659cc1abfc4dfbda0592b6a87d1c13d55d360a9e4
int DNFFLib::ExplodeString(char *cStr,char *cSep,char **pArray,int iMax)

{
  size_t sVar1;
  size_t sVar2;
  int local_1c;
  char *local_18;
  
                    /* Unresolved local var: int iTokenCnt@[???]
                       Unresolved local var: char * pToken@[???]
                       Unresolved local var: char * pLast@[???]
                       Unresolved local var: char * pTail@[???] */
  local_1c = 0;
  if ((iMax < 1) || (cStr == (char *)0x0)) {
    *pArray = cStr;
    local_1c = 0;
  }
  else {
    sVar1 = strlen(cStr);
    local_18 = strtok(cStr,cSep);
    while (local_18 != (char *)0x0) {
      pArray[local_1c] = local_18;
      local_1c = local_1c + 1;
      if (iMax <= local_1c) {
        sVar2 = strlen(local_18);
        if (local_18 + sVar2 == cStr + sVar1) {
          pArray[local_1c] = (char *)0x0;
          return local_1c;
        }
        pArray[local_1c] = local_18 + sVar2 + 1;
        return local_1c;
      }
      local_18 = strtok((char *)0x0,cSep);
    }
  }
  return local_1c;
}

// Address: 0x806b484
// Name: DNFFLib::Sleep_Ext
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:197
// Evidence: ev_6ff8f9671787b5f12e5d0ddcc5575618f1aee11990589fc57a9aa6987a5a7cd6
void DNFFLib::Sleep_Ext(int sec,int usec)

{
  timeval local_14 [2];
  
                    /* Unresolved local var: timeval tv@[???] */
  local_14[0].tv_sec = sec;
  local_14[0].tv_usec = usec;
  select(0,(fd_set *)0x0,(fd_set *)0x0,(fd_set *)0x0,local_14);
  return;
}

// Address: 0x806b4c3
// Name: DNFFLib::Make_Dir
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:217
// Evidence: ev_72ae9ccb06fb3d6e4ada1314c912ffbdfadb9a88d2a8148b618756277fc702b5
void DNFFLib::Make_Dir(char *szdir_name)

{
  DIR *pDVar1;
  
                    /* Unresolved local var: DIR * p_dir@[???] */
  pDVar1 = opendir(szdir_name);
  if (pDVar1 == (DIR *)0x0) {
    mkdir(szdir_name,0x1ff);
  }
  return;
}

// Address: 0x806b4f2
// Name: DNFFLib::get_rand_int
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:244
// Evidence: ev_d0dcb1e0f31c19dab7dd8058b8f47171f2e9200ab215574399f267b678f15c50
int DNFFLib::get_rand_int(int divide)

{
  int iVar1;
  int iVar2;
  uint uVar3;
  int iVar4;
  
  if (divide < 0) {
    uVar3 = 0;
  }
  else if (divide == 0) {
    uVar3 = rand();
  }
  else {
                    /* Unresolved local var: int seed@[???] */
    iVar4 = rand();
    if (divide < iVar4) {
      iVar4 = rand();
      uVar3 = iVar4 % divide;
    }
    else {
                    /* Unresolved local var: uint result@[???] */
      iVar4 = iVar4 * 0x41c64e6d + 0x3039;
      iVar1 = iVar4 * 0x41c64e6d + 0x3039;
      iVar2 = iVar1 * 0x41c64e6d + 0x3039;
      uVar3 = (((int)(((uint)(iVar4 >> 0x1f) >> 0x10) + iVar4) >> 0x10 & 0x7ffU) << 10 ^
              (int)(((uint)(iVar1 >> 0x1f) >> 0x10) + iVar1) >> 0x10 & 0x3ffU) << 10 ^
              (int)(((uint)(iVar2 >> 0x1f) >> 0x10) + iVar2) >> 0x10 & 0x3ffU;
      if ((uint)divide < uVar3) {
        uVar3 = uVar3 % (uint)divide;
      }
    }
  }
  return uVar3;
}

// Address: 0x806b5e7
// Name: DNFFLib::CharacSetSwitch
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:293
// Evidence: ev_fac699f6badbe507a3d29b9f24dec87d9dabe9c2e99066380f1e244907f1eeac
bool DNFFLib::CharacSetSwitch(char *_from,char *_to,char *in_string,char *out_string)

{
  bool bVar1;
  int *piVar2;
  char *pcVar3;
  size_t local_28;
  size_t local_24;
  char *local_20;
  char *local_1c;
  size_t local_18;
  size_t local_14;
  iconv_t local_10;
  
                    /* Unresolved local var: char * SrcPtr@[???]
                       Unresolved local var: char * DstPtr@[???]
                       Unresolved local var: size_t size1@[???]
                       Unresolved local var: size_t size2@[???]
                       Unresolved local var: size_t string_size@[???]
                       Unresolved local var: size_t cc@[???]
                       Unresolved local var: iconv_t it@[???] */
  local_1c = (char *)0x0;
  local_20 = (char *)0x0;
  local_24 = 0;
  local_28 = 0;
  local_18 = 0;
  local_10 = iconv_open(_to,_from);
  if (local_10 == (iconv_t)0xffffffff) {
    piVar2 = __errno_location();
    pcVar3 = strerror(*piVar2);
    printf("iconv_open error : %s\n",pcVar3);
    bVar1 = false;
  }
  else {
    local_1c = in_string;
    local_20 = out_string;
    local_24 = strlen(in_string);
    local_28 = local_24 * 3;
    local_18 = local_28;
    local_14 = iconv(local_10,&local_1c,&local_24,&local_20,&local_28);
    if (local_14 == 0xffffffff) {
      piVar2 = __errno_location();
      pcVar3 = strerror(*piVar2);
      printf("iconv error : %s\n",pcVar3);
      bVar1 = false;
    }
    else {
      out_string[local_18 - local_28] = '\0';
      iconv_close(local_10);
      bVar1 = true;
    }
  }
  return bVar1;
}

// Address: 0x806b6fa
// Name: DNFFLib::ConvertGBKtoUTF8
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:339
// Evidence: ev_120c8055f358112639007f44f27da2f72d6520398678b8235363961af8aeabc5
bool DNFFLib::ConvertGBKtoUTF8(char *GBK_Buf,char *UTF8_Buf)

{
  bool bVar1;
  
  bVar1 = CharacSetSwitch("GBK","UTF-8",GBK_Buf,UTF8_Buf);
  return bVar1;
}

// Address: 0x806b737
// Name: DNFFLib::ConvertUTF8toGBK
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:357
// Evidence: ev_86efc45764fe30837ced417153ad4e9abf50d6954cda60e7fd77f7341a50f72c
bool DNFFLib::ConvertUTF8toGBK(char *UTF8_Buf,char *GBK_Buf)

{
  bool bVar1;
  
  bVar1 = CharacSetSwitch("UTF-8","GBK",UTF8_Buf,GBK_Buf);
  return bVar1;
}

// Address: 0x806b774
// Name: CodePage::initCodePage
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:378
// Evidence: ev_17646f71286e5297a23186c92a76404eb52d14f74d7c901212d452eeaf8c502a
void CodePage::initCodePage(void)

{
  std::string::operator=(&gClientEncoding,"UTF-8");
  std::string::operator=(&gScriptEncoding,"BIG5");
  std::string::operator=(&gDatabaseEncoding,"UTF-8");
  return;
}

// Address: 0x806b7b8
// Name: CodePage::script
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:399
// Evidence: ev_3fcf29c4c48830b02f260a056fbc1ce34b2d574df2eb780ab5c07f48cc88ee37
char * CodePage::script(void)

{
  char *pcVar1;
  
  pcVar1 = (char *)std::string::c_str();
  return pcVar1;
}

// Address: 0x806b7cc
// Name: CodePage::database
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:404
// Evidence: ev_bef2909a78ccb5ed3b728bf2721db65ecb3218cd3ca7fa6461ae03a1ad1093d3
char * CodePage::database(void)

{
  char *pcVar1;
  
  pcVar1 = (char *)std::string::c_str();
  return pcVar1;
}

// Address: 0x806b7e0
// Name: CodePage::client
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:409
// Evidence: ev_d0790bf352f2207f60c2b3c26151aab6cb466a52b8cb15589454caf477ff02ff
char * CodePage::client(void)

{
  char *pcVar1;
  
  pcVar1 = (char *)std::string::c_str();
  return pcVar1;
}

// Address: 0x806b7f4
// Name: CodePage::script2Database
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:414
// Evidence: ev_1f81bca8441f704a1a5cc1d1eb2b882c2c66e1d19fd7e11d72ce5c07edc55c20
bool CodePage::script2Database(char *src,char *dest)

{
  bool bVar1;
  int iVar2;
  char *_to;
  char *_from;
  
  iVar2 = std::string::compare(&gDatabaseEncoding);
  if (iVar2 == 0) {
    bVar1 = true;
  }
  else {
    _to = (char *)std::string::c_str();
    _from = (char *)std::string::c_str();
    bVar1 = DNFFLib::CharacSetSwitch(_from,_to,src,dest);
  }
  return bVar1;
}

// Address: 0x806b859
// Name: CodePage::database2Script
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:422
// Evidence: ev_dd874eac55628e45971b698226d7bae503d5f90f8360cb05b4273b90ece3b844
bool CodePage::database2Script(char *src,char *dest)

{
  bool bVar1;
  int iVar2;
  char *_to;
  char *_from;
  
  iVar2 = std::string::compare(&gDatabaseEncoding);
  if (iVar2 == 0) {
    bVar1 = true;
  }
  else {
    _to = (char *)std::string::c_str();
    _from = (char *)std::string::c_str();
    bVar1 = DNFFLib::CharacSetSwitch(_from,_to,src,dest);
  }
  return bVar1;
}

// Address: 0x806b8be
// Name: CodePage::client2Database
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:430
// Evidence: ev_8d3a7fac915ba54849071b160c71b3f75ab12ad22e8cdb7d4038399efc6cbff1
bool CodePage::client2Database(char *src,char *dest)

{
  bool bVar1;
  int iVar2;
  char *_to;
  char *_from;
  
  iVar2 = std::string::compare(&gDatabaseEncoding);
  if (iVar2 == 0) {
    bVar1 = true;
  }
  else {
    _to = (char *)std::string::c_str();
    _from = (char *)std::string::c_str();
    bVar1 = DNFFLib::CharacSetSwitch(_from,_to,src,dest);
  }
  return bVar1;
}

// Address: 0x806b923
// Name: CodePage::database2Client
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:438
// Evidence: ev_250436b1a82eeb9ebe82081878902ab10ad6789d59bc946d13b08157d34c61a0
bool CodePage::database2Client(char *src,char *dest)

{
  bool bVar1;
  int iVar2;
  char *_to;
  char *_from;
  
  iVar2 = std::string::compare(&gDatabaseEncoding);
  if (iVar2 == 0) {
    bVar1 = true;
  }
  else {
    _to = (char *)std::string::c_str();
    _from = (char *)std::string::c_str();
    bVar1 = DNFFLib::CharacSetSwitch(_from,_to,src,dest);
  }
  return bVar1;
}

// Address: 0x806b988
// Name: PrintBackTrace
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:454
// Evidence: ev_d89b9119c6f4381803cb39c44568535e74aef3491b8e90c35c546d20e07ad8e9
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void PrintBackTrace(void)

{
  char *format;
  undefined1 local_1b0 [400];
  CMyFileLog local_20;
  void *local_18;
  int local_14;
  int local_10;
  
                    /* Unresolved local var: void *[100] buffer@[???]
                       Unresolved local var: char * * stack_strings@[???]
                       Unresolved local var: int nptrs@[???] */
  local_14 = backtrace(local_1b0,100);
  local_18 = (void *)backtrace_symbols(local_1b0,local_14);
  if (local_18 != (void *)0x0) {
                    /* Unresolved local var: int index@[???] */
    for (local_10 = 0; local_10 < local_14; local_10 = local_10 + 1) {
      format = *(char **)(local_10 * 4 + (int)local_18);
      CMyFileLog::CMyFileLog(&local_20,"PrintBackTrace",0x1d1);
      CMyFileLog::operator()(&local_20,"./log/BackTrace",format);
    }
    free(local_18);
  }
  return;
}

// Address: 0x806ba37
// Name: NumberToString
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:502
// Evidence: ev_35f2223079e29cab2e52eba6c59c76abf3769bc9ab51482c289c67ba1915836a
char * NumberToString(uint num,int index)

{
  int *in_GS_OFFSET;
  
  sprintf((char *)(index * 0x40 + *in_GS_OFFSET + -0x3c210),"%u",num);
  return (char *)(index * 0x40 + *in_GS_OFFSET + -0x3c210);
}

// Address: 0x806ba84
// Name: NumberToString
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:515
// Evidence: ev_db231609d99be5fca4ef9a4109fc7968af9c916cf1cf7457416d25b9bfc8c0cb
char * NumberToString(UInt64 num,int index)

{
  int *in_GS_OFFSET;
  
  sprintf((char *)(index * 0x40 + *in_GS_OFFSET + -0x3c210),"%qu",(undefined4)num,num._4_4_);
  return (char *)(index * 0x40 + *in_GS_OFFSET + -0x3c210);
}

// Address: 0x806bae6
// Name: StringToNumber
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:540
// Evidence: ev_34cc9c884762eabc1e9e11b465250dc5dff644033ae3b9f91354fbff03cb2c23
uint StringToNumber(char *pNumber32)

{
  uint uVar1;
  
  if (pNumber32 == (char *)0x0) {
    uVar1 = 0;
  }
  else {
    uVar1 = strtoul(pNumber32,(char **)0x0,10);
  }
  return uVar1;
}

// Address: 0x806bb16
// Name: GetCurrentResetBaseTime
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:551
// Evidence: ev_dbdcec491be2eb6b37bb7ec2bccaf653a32226724bf28261ae21fff1628d8371
time_t GetCurrentResetBaseTime(time_t now_t,int base_hour)

{
  time_t tVar1;
  tm local_78;
  tm local_4c;
  int local_20;
  tm *local_1c;
  tm *local_18;
  undefined4 local_14;
  int local_10;
  
                    /* Unresolved local var: time_t yester_time@[???]
                       Unresolved local var: tm result1@[???]
                       Unresolved local var: tm result2@[???]
                       Unresolved local var: tm * tm_ptr@[???]
                       Unresolved local var: tm * tm_ptr_yester@[???]
                       Unresolved local var: int day@[???]
                       Unresolved local var: int reset_time@[???] */
  local_20 = now_t + -0x15180;
  local_1c = localtime_r(&now_t,&local_4c);
  local_18 = localtime_r(&local_20,&local_78);
  local_14 = 0;
  local_10 = base_hour;
  if ((local_1c->tm_hour < 0) || (base_hour <= local_1c->tm_hour)) {
    local_1c->tm_hour = base_hour;
    local_1c->tm_min = 0;
    local_1c->tm_sec = 0;
    tVar1 = mktime(local_1c);
  }
  else {
    local_18->tm_hour = base_hour;
    local_18->tm_min = 0;
    local_18->tm_sec = 0;
    tVar1 = mktime(local_18);
  }
  return tVar1;
}

// Address: 0x806bbc8
// Name: checkTimeToday
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:579
// Evidence: ev_830c20c85fca8cb1ecaf283adc678edb23b1c534e816902c7f5eb0674b48b345
bool checkTimeToday(time_t now_t,int base_hour)

{
  tm local_78;
  tm local_4c;
  int local_20;
  tm *local_1c;
  bool local_d;
  
                    /* Unresolved local var: time_t yester_time@[???]
                       Unresolved local var: tm result1@[???]
                       Unresolved local var: tm result2@[???]
                       Unresolved local var: tm * tm_ptr@[???]
                       Unresolved local var: tm * tm_ptr_yester@[???]
                       Unresolved local var: int reset_time@[???]
                       Unresolved local var: bool today@[???] */
  local_20 = now_t + -0x15180;
  local_1c = localtime_r(&now_t,&local_4c);
  localtime_r(&local_20,&local_78);
  if ((local_1c->tm_hour < 0) || (base_hour <= local_1c->tm_hour)) {
    local_d = true;
  }
  else {
    local_d = false;
  }
  return local_d;
}

// Address: 0x806bc35
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:597
// Evidence: ev_da813254b08fe5eae4f5f4b1865f3aebd82fab58bcde41395769f58a5519a172
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
    std::string::string(&gClientEncoding);
    __cxa_atexit(std::string::~string,&gClientEncoding,&__dso_handle);
    std::string::string(&gScriptEncoding);
    __cxa_atexit(std::string::~string,&gScriptEncoding,&__dso_handle);
    std::string::string(&gDatabaseEncoding);
    __cxa_atexit(std::string::~string,&gDatabaseEncoding,&__dso_handle);
  }
  return;
}

// Address: 0x806bcf8
// Name: _GLOBAL__I__Z8Char2HexhPc
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFunctionLib.cpp:597
// Evidence: ev_7ba02c3e7298e846d9b3502a561e585d3f87f258129a868b3700ec36b81dceec
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__Z8Char2HexhPc(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

