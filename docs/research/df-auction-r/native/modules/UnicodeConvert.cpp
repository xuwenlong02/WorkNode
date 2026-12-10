/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80967c4
// Name: getCodePage
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:27
// Evidence: ev_53b386ad407c46d0d08b8557f9ea5471e67a5b86eae4b18ca77d0cbea6b1ed84
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

int getCodePage(void)

{
  return gCodePage;
}

// Address: 0x80967ce
// Name: setCodePage
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:32
// Evidence: ev_acefc6be6d68fb67ddcdeb1e32b919598a8cbee84ecb0d1a38801b690ee3b11b
int setCodePage(int nNewCodePage)

{
  int iVar1;
  
  iVar1 = gCodePage;
                    /* Unresolved local var: int last_code_page@[???] */
  gCodePage = nNewCodePage;
  return iVar1;
}

// Address: 0x80967e9
// Name: getMbcsBuffer
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:39
// Evidence: ev_1672d7fcbda823d4eef49ad704b51847f68bd969ebe089d35f4be9c4476ab99e
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

char * getMbcsBuffer(void)

{
  int *in_GS_OFFSET;
  
  return (char *)(in_GS_OFFSET[-0xc804] * 0x1000 + *in_GS_OFFSET + -0x3c010);
}

// Address: 0x8096808
// Name: getUnicodeBuffer
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:44
// Evidence: ev_6e734844ede4dc290d10bc63236d9270481e8f313086b979bf71e7401b7b91ea
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

wchar_t * getUnicodeBuffer(void)

{
  int *in_GS_OFFSET;
  
  return (wchar_t *)(in_GS_OFFSET[-0x2803] * 0x4000 + *in_GS_OFFSET + -0x3200c);
}

// Address: 0x8096827
// Name: getTCharBuffer
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:49
// Evidence: ev_4d3373436a7caf899186e5baed9b730c2d553d8b669924c79a6a4fb10c5e5a45
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

TCHAR * getTCharBuffer(void)

{
  int *in_GS_OFFSET;
  
  return (TCHAR *)(in_GS_OFFSET[-2] * 0x1000 + *in_GS_OFFSET + -0xa008);
}

// Address: 0x8096846
// Name: getMbcsBufferSize
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:54
// Evidence: ev_d48b58f85b47a4ccba86999577d731dca45fb4a18f863aa4cb9ca3375fafe87e
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

int getMbcsBufferSize(void)

{
  return 0x1000;
}

// Address: 0x8096850
// Name: getUnicodeBufferSize
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:59
// Evidence: ev_8df8ff5c33a864506e5841e0d914a4a263cfa528b46522937837c40241a7a994
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

int getUnicodeBufferSize(void)

{
  return 0x4000;
}

// Address: 0x809685a
// Name: getTCharBufferSize
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:64
// Evidence: ev_407a59a6b5f550558c92b006a3e3680552c8d74e41445580b0e0d0f860ff7d2a
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

int getTCharBufferSize(void)

{
  return 0x1000;
}

// Address: 0x8096864
// Name: toTString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:149
// Evidence: ev_f9da1efab5ddb9a4e67d8801873e7739987b1011355d7a20fcce54ec4a208630
TCHAR * toTString(string *sSrc)

{
  TCHAR *pTVar1;
  
  pTVar1 = (TCHAR *)std::string::c_str();
  return pTVar1;
}

// Address: 0x8096877
// Name: toTString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:154
// Evidence: ev_addb25b67f6c5832db1c3d632bfb068877e73fb64072dbdf87654d52b0e8adea
TCHAR * toTString(wstring *sSrc)

{
  int iVar1;
  wchar_t *__pwcs;
  size_t sVar2;
  int *in_GS_OFFSET;
  
                    /* Unresolved local var: int curindex@[???]
                       Unresolved local var: int nRet@[???] */
  iVar1 = in_GS_OFFSET[-2];
  __pwcs = (wchar_t *)std::wstring::c_str();
  sVar2 = wcstombs((char *)(iVar1 * 0x1000 + *in_GS_OFFSET + -0xa008),__pwcs,0x1000);
  *(undefined1 *)(*in_GS_OFFSET + iVar1 * 0x1000 + sVar2 + -0xa008) = 0;
  in_GS_OFFSET[-2] = (in_GS_OFFSET[-2] + 1) % 10;
  return (TCHAR *)(iVar1 * 0x1000 + *in_GS_OFFSET + -0xa008);
}

// Address: 0x8096929
// Name: toTString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:168
// Evidence: ev_3efa61a4676f0bdd41972d8ffa7ce3f425848d9b472ef06e5d961f562eb90e74
TCHAR * toTString(char *pszSrc)

{
  return pszSrc;
}

// Address: 0x8096931
// Name: toTString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:173
// Evidence: ev_b354db63a1b43c39b19dc6194bc72e244c3c739ccb5bc17b7be956d02eced9de
TCHAR * toTString(wchar_t *pszSrc)

{
  int iVar1;
  size_t sVar2;
  int *in_GS_OFFSET;
  
                    /* Unresolved local var: int curindex@[???]
                       Unresolved local var: int nRet@[???] */
  iVar1 = in_GS_OFFSET[-2];
  sVar2 = wcstombs((char *)(iVar1 * 0x1000 + *in_GS_OFFSET + -0xa008),pszSrc,0x1000);
  *(undefined1 *)(*in_GS_OFFSET + iVar1 * 0x1000 + sVar2 + -0xa008) = 0;
  in_GS_OFFSET[-2] = (in_GS_OFFSET[-2] + 1) % 10;
  return (TCHAR *)(iVar1 * 0x1000 + *in_GS_OFFSET + -0xa008);
}

// Address: 0x80969da
// Name: toTString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:187
// Evidence: ev_81cb018ea3a7180092c81394d7d9a1379982f1d7dc810a4a3b56753acf93220e
void toTString(string *sSrc,tstring *sDst)

{
  std::string::operator=(sDst,sSrc);
  return;
}

// Address: 0x80969f4
// Name: toTString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:192
// Evidence: ev_f26b601bcd0ef5152c509a544a046bba7bed62ca51f9c3ab90c8becf00cea58b
void toTString(wstring *sSrc,tstring *sDst)

{
  int iVar1;
  wchar_t *__pwcs;
  size_t sVar2;
  int *in_GS_OFFSET;
  
                    /* Unresolved local var: int curindex@[???]
                       Unresolved local var: int nRet@[???] */
  iVar1 = in_GS_OFFSET[-2];
  __pwcs = (wchar_t *)std::wstring::c_str();
  sVar2 = wcstombs((char *)(iVar1 * 0x1000 + *in_GS_OFFSET + -0xa008),__pwcs,0x1000);
  *(undefined1 *)(*in_GS_OFFSET + iVar1 * 0x1000 + sVar2 + -0xa008) = 0;
  std::string::operator=(sDst,(char *)(iVar1 * 0x1000 + *in_GS_OFFSET + -0xa008));
  in_GS_OFFSET[-2] = (in_GS_OFFSET[-2] + 1) % 10;
  return;
}

// Address: 0x8096ab5
// Name: toTString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:206
// Evidence: ev_8a1abb3dd3bc37a7a68e70e6c736a6daabbcb57f0c22e5eb93b2cbcb78e250de
void toTString(char *pszSrc,tstring *sDst)

{
  std::string::operator=(sDst,pszSrc);
  return;
}

// Address: 0x8096acf
// Name: toTString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:211
// Evidence: ev_ea947d7745b15c72bf8d4f8e0ad19c1765265b7d65a6c4285fe2f89b1adfcfc1
void toTString(wchar_t *pszSrc,tstring *sDst)

{
  int iVar1;
  size_t sVar2;
  int *in_GS_OFFSET;
  
                    /* Unresolved local var: int curindex@[???]
                       Unresolved local var: int nRet@[???] */
  iVar1 = in_GS_OFFSET[-2];
  sVar2 = wcstombs((char *)(iVar1 * 0x1000 + *in_GS_OFFSET + -0xa008),pszSrc,0x1000);
  *(undefined1 *)(*in_GS_OFFSET + iVar1 * 0x1000 + sVar2 + -0xa008) = 0;
  std::string::operator=(sDst,(char *)(iVar1 * 0x1000 + *in_GS_OFFSET + -0xa008));
  in_GS_OFFSET[-2] = (in_GS_OFFSET[-2] + 1) % 10;
  return;
}

// Address: 0x8096b87
// Name: toMbcs
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:227
// Evidence: ev_69193d28f5a7035710e4327fc3c83da8f97108248d6b5860e29dc97e79e2c53c
char * toMbcs(string *sSrc)

{
  char *pcVar1;
  
  pcVar1 = (char *)std::string::c_str();
  return pcVar1;
}

// Address: 0x8096b9a
// Name: toMbcs
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:232
// Evidence: ev_c9755f326c2627a2f1e09c8709fbf180a1659305dd48571b84f88e70b506e1a7
char * toMbcs(wstring *sSrc)

{
  int iVar1;
  wchar_t *__pwcs;
  size_t sVar2;
  int *in_GS_OFFSET;
  
                    /* Unresolved local var: int curindex@[???]
                       Unresolved local var: int nRet@[???] */
  iVar1 = in_GS_OFFSET[-0xc804];
  __pwcs = (wchar_t *)std::wstring::c_str();
  sVar2 = wcstombs((char *)(iVar1 * 0x1000 + *in_GS_OFFSET + -0x3c010),__pwcs,0x1000);
  *(undefined1 *)(*in_GS_OFFSET + iVar1 * 0x1000 + sVar2 + -0x3c010) = 0;
  in_GS_OFFSET[-0xc804] = (in_GS_OFFSET[-0xc804] + 1) % 10;
  return (char *)(iVar1 * 0x1000 + *in_GS_OFFSET + -0x3c010);
}

// Address: 0x8096c4c
// Name: toMbcs
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:246
// Evidence: ev_8cac6c292e2296dcfe0060c85fafd42f312c50e0cb0c26ce048f44d2b26002d2
char * toMbcs(char *pszSrc)

{
  return pszSrc;
}

// Address: 0x8096c54
// Name: toMbcs
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:251
// Evidence: ev_1f6d14a2e6bac8b2faf09dfa017c2cd6901056a38fd4a8d60d286c2eace3cf5f
char * toMbcs(wchar_t *pszSrc)

{
  int iVar1;
  size_t sVar2;
  int *in_GS_OFFSET;
  
                    /* Unresolved local var: int curindex@[???]
                       Unresolved local var: int nRet@[???] */
  iVar1 = in_GS_OFFSET[-0xc804];
  sVar2 = wcstombs((char *)(iVar1 * 0x1000 + *in_GS_OFFSET + -0x3c010),pszSrc,0x1000);
  *(undefined1 *)(*in_GS_OFFSET + iVar1 * 0x1000 + sVar2 + -0x3c010) = 0;
  in_GS_OFFSET[-0xc804] = (in_GS_OFFSET[-0xc804] + 1) % 10;
  return (char *)(iVar1 * 0x1000 + *in_GS_OFFSET + -0x3c010);
}

// Address: 0x8096cfd
// Name: toMbcs
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:265
// Evidence: ev_647851fe6346efd10d5facb1d28e672ade8466a64bea14fdc415353d7b5244a8
void toMbcs(string *sSrc,string *sDst)

{
  std::string::operator=(sDst,sSrc);
  return;
}

// Address: 0x8096d17
// Name: toMbcs
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:270
// Evidence: ev_403936c54fa31674e2346ddc682afaec5a20d79cb64a882eeff22978c36ff103
void toMbcs(wstring *sSrc,string *sDst)

{
  int iVar1;
  wchar_t *__pwcs;
  size_t sVar2;
  int *in_GS_OFFSET;
  
                    /* Unresolved local var: int curindex@[???]
                       Unresolved local var: int nRet@[???] */
  iVar1 = in_GS_OFFSET[-0xc804];
  __pwcs = (wchar_t *)std::wstring::c_str();
  sVar2 = wcstombs((char *)(iVar1 * 0x1000 + *in_GS_OFFSET + -0x3c010),__pwcs,0x1000);
  *(undefined1 *)(*in_GS_OFFSET + iVar1 * 0x1000 + sVar2 + -0x3c010) = 0;
  std::string::operator=(sDst,(char *)(iVar1 * 0x1000 + *in_GS_OFFSET + -0x3c010));
  in_GS_OFFSET[-0xc804] = (in_GS_OFFSET[-0xc804] + 1) % 10;
  return;
}

// Address: 0x8096dd8
// Name: toMbcs
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:284
// Evidence: ev_b8c4de035bc2397a3100419184d617ad60674ad30140b4f7ca7ee72c5b9563a6
void toMbcs(char *pszSrc,string *sDst)

{
  std::string::operator=(sDst,pszSrc);
  return;
}

// Address: 0x8096df2
// Name: toMbcs
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:289
// Evidence: ev_a4a3403eb52aff5442bdc26896f5a701fbe1426d86a1eb9beee6dd3be232f1f9
void toMbcs(wchar_t *pszSrc,string *sDst)

{
  int iVar1;
  size_t sVar2;
  int *in_GS_OFFSET;
  
                    /* Unresolved local var: int curindex@[???]
                       Unresolved local var: int nRet@[???] */
  iVar1 = in_GS_OFFSET[-0xc804];
  sVar2 = wcstombs((char *)(iVar1 * 0x1000 + *in_GS_OFFSET + -0x3c010),pszSrc,0x1000);
  *(undefined1 *)(*in_GS_OFFSET + iVar1 * 0x1000 + sVar2 + -0x3c010) = 0;
  std::string::operator=(sDst,(char *)(iVar1 * 0x1000 + *in_GS_OFFSET + -0x3c010));
  in_GS_OFFSET[-0xc804] = (in_GS_OFFSET[-0xc804] + 1) % 10;
  return;
}

// Address: 0x8096eaa
// Name: toUnicode
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:303
// Evidence: ev_8b5b098c831c4ebeed00dd2ce1565c1f41a3650f9801b4ef2df56ce029603b52
wchar_t * toUnicode(string *sSrc)

{
  int iVar1;
  char *__s;
  size_t sVar2;
  int *in_GS_OFFSET;
  
                    /* Unresolved local var: int curindex@[???]
                       Unresolved local var: int nRet@[???] */
  iVar1 = in_GS_OFFSET[-0x2803];
  __s = (char *)std::string::c_str();
  sVar2 = mbstowcs((wchar_t *)(iVar1 * 0x4000 + *in_GS_OFFSET + -0x3200c),__s,0x1000);
  in_GS_OFFSET[iVar1 * 0x1000 + sVar2 + -0xc803] = 0;
  in_GS_OFFSET[-0x2803] = (in_GS_OFFSET[-0x2803] + 1) % 10;
  return (wchar_t *)(iVar1 * 0x4000 + *in_GS_OFFSET + -0x3200c);
}

// Address: 0x8096f54
// Name: toUnicode
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:317
// Evidence: ev_0151eafc489bc8172b8523840b6e55e67a0ba07230ed6c9e4cd35f5a1675bd4a
wchar_t * toUnicode(wstring *sSrc)

{
  wchar_t *pwVar1;
  
  pwVar1 = (wchar_t *)std::wstring::c_str();
  return pwVar1;
}

// Address: 0x8096f67
// Name: toUnicode
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:322
// Evidence: ev_71ec53a7e106350b8bc60dd4a0285d1d632019c2f5e0476090207d7d0715c51b
wchar_t * toUnicode(char *pszSrc)

{
  int iVar1;
  size_t sVar2;
  int *in_GS_OFFSET;
  
                    /* Unresolved local var: int curindex@[???]
                       Unresolved local var: int nRet@[???] */
  iVar1 = in_GS_OFFSET[-0x2803];
  sVar2 = mbstowcs((wchar_t *)(iVar1 * 0x4000 + *in_GS_OFFSET + -0x3200c),pszSrc,0x1000);
  in_GS_OFFSET[iVar1 * 0x1000 + sVar2 + -0xc803] = 0;
  in_GS_OFFSET[-0x2803] = (in_GS_OFFSET[-0x2803] + 1) % 10;
  return (wchar_t *)(iVar1 * 0x4000 + *in_GS_OFFSET + -0x3200c);
}

// Address: 0x8097008
// Name: toUnicode
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:336
// Evidence: ev_b0c4a3243266cb8c73937a52bf572a9cf318e32cabb1ff6ff93ba49e851de03a
wchar_t * toUnicode(wchar_t *pszSrc)

{
  return pszSrc;
}

// Address: 0x8097010
// Name: toUnicode
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:341
// Evidence: ev_225ae462d02b36d2820aa890167379dd6223b7413839905dc6a1b6c54927799b
void toUnicode(string *sSrc,wstring *sDst)

{
  int iVar1;
  char *__s;
  size_t sVar2;
  int *in_GS_OFFSET;
  
                    /* Unresolved local var: int curindex@[???]
                       Unresolved local var: int nRet@[???] */
  iVar1 = in_GS_OFFSET[-0x2803];
  __s = (char *)std::string::c_str();
  sVar2 = mbstowcs((wchar_t *)(iVar1 * 0x4000 + *in_GS_OFFSET + -0x3200c),__s,0x1000);
  in_GS_OFFSET[iVar1 * 0x1000 + sVar2 + -0xc803] = 0;
  std::wstring::operator=(sDst,(wchar_t *)(iVar1 * 0x4000 + *in_GS_OFFSET + -0x3200c));
  in_GS_OFFSET[-0x2803] = (in_GS_OFFSET[-0x2803] + 1) % 10;
  return;
}

// Address: 0x80970c9
// Name: toUnicode
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:355
// Evidence: ev_79cdb1b4d24ee2901bf0ee53453dd20c1c3bce135b69f795eb4542ecdc83178e
void toUnicode(wstring *sSrc,wstring *sDst)

{
  std::wstring::operator=(sDst,sSrc);
  return;
}

// Address: 0x80970e3
// Name: toUnicode
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:360
// Evidence: ev_95c6eac0270134d78da6bf2f5624c7ac775a5ce4f41785c5702c8a54a10a7a6e
void toUnicode(char *pszSrc,wstring *sDst)

{
  int iVar1;
  size_t sVar2;
  int *in_GS_OFFSET;
  
                    /* Unresolved local var: int curindex@[???]
                       Unresolved local var: int nRet@[???] */
  iVar1 = in_GS_OFFSET[-0x2803];
  sVar2 = mbstowcs((wchar_t *)(iVar1 * 0x4000 + *in_GS_OFFSET + -0x3200c),pszSrc,0x1000);
  in_GS_OFFSET[iVar1 * 0x1000 + sVar2 + -0xc803] = 0;
  std::wstring::operator=(sDst,(wchar_t *)(iVar1 * 0x4000 + *in_GS_OFFSET + -0x3200c));
  in_GS_OFFSET[-0x2803] = (in_GS_OFFSET[-0x2803] + 1) % 10;
  return;
}

// Address: 0x8097193
// Name: toUnicode
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:374
// Evidence: ev_f550bf9f791cc3a6c20304911801b123632938ca980d758773f6fdd6281b9a2c
void toUnicode(wchar_t *pszSrc,wstring *sDst)

{
  std::wstring::operator=(sDst,pszSrc);
  return;
}

// Address: 0x80971ad
// Name: convertToWideString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:381
// Evidence: ev_d8d5ce5ed8db658d6857843de13c0fecce576be074efbd17623d1628d84c388c
WideString * convertToWideString(WideString *__return_storage_ptr__,char *src)

{
  convertToWideString(__return_storage_ptr__,src,gCodePage);
  return __return_storage_ptr__;
}

// Address: 0x80971e0
// Name: convertToWideString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:389
// Evidence: ev_3b6eb298276912b0d9a4aed444b649a69e074893eb63a28f0b221076434a040b
WideString * convertToWideString(WideString *__return_storage_ptr__,char *src,uint32 codePage)

{
  size_t sVar1;
  uint length;
  WideStringData *this;
  wchar_t *__pwcs;
  
                    /* Unresolved local var: size_t size@[???]
                       Unresolved local var: int32 newLength@[???]
                       Unresolved local var: WideStringData * newData@[???] */
  sVar1 = mbstowcs((wchar_t *)0x0,src,0);
  if (sVar1 == 0xffffffff) {
    WideString::WideString(__return_storage_ptr__);
  }
  else {
    length = sVar1 >> 2;
    if (length == 0) {
      WideString::WideString(__return_storage_ptr__);
    }
    else {
      this = WideStringData::create(length);
      __pwcs = WideStringData::getBuffer(this);
      mbstowcs(__pwcs,src,(length + 1) * 4);
      WideString::WideString(__return_storage_ptr__,this);
    }
  }
  return __return_storage_ptr__;
}

// Address: 0x809728b
// Name: convertToWideString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:413
// Evidence: ev_6d8f8c048556be557d572a6413177e585d0bfc1fd8cf529c8fcffd1c4d2da78e
WideString * convertToWideString(WideString *__return_storage_ptr__,CharString *src)

{
  char *src_00;
  
  src_00 = CharString::c_str(src);
  convertToWideString(__return_storage_ptr__,src_00);
  return __return_storage_ptr__;
}

// Address: 0x80972c2
// Name: convertToWideString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:418
// Evidence: ev_ba4fd45d1d48874c3066a5ee29858f27f2213a378fbc4b8129dbb2c792b1eb27
WideString * convertToWideString(WideString *__return_storage_ptr__,CharString *src,uint32 codePage)

{
  char *src_00;
  
  src_00 = CharString::c_str(src);
  convertToWideString(__return_storage_ptr__,src_00,codePage);
  return __return_storage_ptr__;
}

// Address: 0x8097300
// Name: convertToCharString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:423
// Evidence: ev_709c1636fd4ee83bcaf5ab5d7234f37d285d2163537fb649143b07945ef00c46
CharString * convertToCharString(CharString *__return_storage_ptr__,wchar *src)

{
  convertToCharString(__return_storage_ptr__,src,gCodePage);
  return __return_storage_ptr__;
}

// Address: 0x8097333
// Name: convertToCharString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:431
// Evidence: ev_922a1a523507799f14d0fea4a403235ce82ab141e1663db638d2b123e6149ba5
CharString * convertToCharString(CharString *__return_storage_ptr__,wchar *src,uint32 codePage)

{
  size_t length;
  CharStringData *this;
  char *__s;
  
                    /* Unresolved local var: size_t size@[???]
                       Unresolved local var: int32 newLength@[???]
                       Unresolved local var: CharStringData * newData@[???] */
  length = wcstombs((char *)0x0,src,0);
  if (length == 0xffffffff) {
    CharString::CharString(__return_storage_ptr__);
  }
  else if (length == 0) {
    CharString::CharString(__return_storage_ptr__);
  }
  else {
    this = CharStringData::create(length);
    __s = CharStringData::getBuffer(this);
    wcstombs(__s,src,length + 1);
    CharString::CharString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x80973d8
// Name: convertToCharString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:454
// Evidence: ev_ad4dfef48522c76fac5131416d0e90bd79da63e226ddd4b06d382a4ee0795188
CharString * convertToCharString(CharString *__return_storage_ptr__,WideString *src)

{
  wchar *src_00;
  
  src_00 = WideString::c_str(src);
  convertToCharString(__return_storage_ptr__,src_00);
  return __return_storage_ptr__;
}

// Address: 0x809740f
// Name: convertToCharString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:459
// Evidence: ev_19ec23b9e33dc4cf722bb67e499f3a15d5228beea5f0d6329a46cce1f8a0bbc0
CharString * convertToCharString(CharString *__return_storage_ptr__,WideString *src,uint32 codePage)

{
  wchar *src_00;
  
  src_00 = WideString::c_str(src);
  convertToCharString(__return_storage_ptr__,src_00,codePage);
  return __return_storage_ptr__;
}

// Address: 0x809744d
// Name: convertToWideString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:464
// Evidence: ev_353c087f607166eb6d72e24d8394e8fedfc3b9ce00d98b469c0cdd2395bfa361
WideString * convertToWideString(WideString *__return_storage_ptr__,WideString *src)

{
  WideString::WideString(__return_storage_ptr__,src);
  return __return_storage_ptr__;
}

// Address: 0x8097474
// Name: convertToCharString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:469
// Evidence: ev_9d37da33aeae2d133bc23f4becccf57987aa66a44b821590d1d44aaf6099bffe
CharString * convertToCharString(CharString *__return_storage_ptr__,CharString *src)

{
  CharString::CharString(__return_storage_ptr__,src);
  return __return_storage_ptr__;
}

// Address: 0x809749b
// Name: convertToUtf8
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:476
// Evidence: ev_46eac889496f97b29e73df2d92c583e9a1c6f24574d08f5412504bfae16bab6a
bool convertToUtf8(wchar *source,int32 sourceLen,CharString *dest)

{
  byte bVar1;
  byte bVar2;
  CharString *src;
  CharString local_2c;
  int local_28;
  CharStringData *local_24;
  byte *local_20;
  int local_1c;
  int local_18;
  int local_14;
  int local_10;
  
                    /* Unresolved local var: int32 newLength@[???]
                       Unresolved local var: CharStringData * newData@[???]
                       Unresolved local var: char * newBuf@[???] */
  local_28 = 0;
                    /* Unresolved local var: int32 i@[???] */
  local_1c = 0;
  while (local_1c < sourceLen) {
                    /* Unresolved local var: wchar c@[???] */
    local_18 = source[local_1c];
    if (local_18 < 0x80) {
      local_28 = local_28 + 1;
      local_1c = local_1c + 1;
    }
    else if (local_18 < 0x800) {
      local_28 = local_28 + 2;
      local_1c = local_1c + 1;
    }
    else {
      local_28 = local_28 + 3;
      local_1c = local_1c + 1;
    }
  }
  if (local_28 == 0) {
    CharString::operator=(dest,"");
  }
  else {
    local_24 = CharStringData::createTerminated(local_28);
    local_20 = (byte *)CharStringData::getBuffer(local_24);
                    /* Unresolved local var: int32 i@[???] */
    for (local_14 = 0; local_14 < sourceLen; local_14 = local_14 + 1) {
                    /* Unresolved local var: wchar c@[???] */
      local_10 = source[local_14];
      bVar2 = (byte)local_10;
      if (local_10 < 0x80) {
        *local_20 = bVar2;
        local_20 = local_20 + 1;
      }
      else {
        bVar1 = (byte)(local_10 >> 6);
        if (local_10 < 0x800) {
          *local_20 = bVar1 | 0xc0;
          local_20[1] = bVar2 & 0x3f | 0x80;
          local_20 = local_20 + 2;
        }
        else {
          *local_20 = (byte)(local_10 >> 0xc) | 0xe0;
          local_20[1] = bVar1 & 0x3f | 0x80;
          local_20[2] = bVar2 & 0x3f | 0x80;
          local_20 = local_20 + 3;
        }
      }
    }
    CharString::CharString(&local_2c,local_24);
    src = &local_2c;
                    /* try { // try from 0809760e to 08097612 has its CatchHandler @ 08097615 */
    CharString::operator=(dest,src);
    CharString::~CharString(&local_2c,(int)src);
  }
  return true;
}

// Address: 0x8097647
// Name: convertFromUtf8
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/UnicodeConvert.cpp:538
// Evidence: ev_e268ae389199d2937b32d7430fa53fddf65ac5fad3526a7e48ff31f4e4455cbf
bool convertFromUtf8(char *source,int32 sourceLen,WideString *dest)

{
  WideString *src;
  WideString local_2c;
  int local_28;
  WideStringData *local_24;
  uint *local_20;
  int local_1c;
  byte local_15;
  int local_14;
  byte local_d;
  
                    /* Unresolved local var: int32 newLength@[???]
                       Unresolved local var: WideStringData * newData@[???]
                       Unresolved local var: wchar * newBuf@[???] */
  local_28 = 0;
                    /* Unresolved local var: int32 i@[???] */
  local_1c = 0;
  while (local_1c < sourceLen) {
                    /* Unresolved local var: byte c@[???] */
    local_15 = source[local_1c];
    if ((char)local_15 < '\0') {
      if ((local_15 < 0xe0) && (local_1c + 1 < sourceLen)) {
        local_28 = local_28 + 1;
        local_1c = local_1c + 2;
      }
      else {
        if ((0xef < local_15) || (sourceLen <= local_1c + 2)) {
          return false;
        }
        local_28 = local_28 + 1;
        local_1c = local_1c + 3;
      }
    }
    else {
      local_28 = local_28 + 1;
      local_1c = local_1c + 1;
    }
  }
  if (local_28 == 0) {
    WideString::operator=(dest,(wchar *)&DAT_0815e078);
  }
  else {
    local_24 = WideStringData::createTerminated(local_28);
    local_20 = (uint *)WideStringData::getBuffer(local_24);
                    /* Unresolved local var: int32 i@[???] */
    local_14 = 0;
    while (local_14 < sourceLen) {
                    /* Unresolved local var: byte c@[???] */
      local_d = source[local_14];
      if ((char)local_d < '\0') {
        if ((local_d < 0xe0) && (local_14 + 1 < sourceLen)) {
          *local_20 = (local_d & 0x1f) * 0x40 + ((int)source[local_14 + 1] & 0x3fU);
          local_20 = local_20 + 1;
          local_14 = local_14 + 2;
        }
        else {
          if ((0xef < local_d) || (sourceLen <= local_14 + 2)) {
            return false;
          }
          *local_20 = (local_d & 0xf) * 0x1000 + ((int)source[local_14 + 1] & 0x3fU) * 0x40 +
                      ((int)source[local_14 + 2] & 0x3fU);
          local_20 = local_20 + 1;
          local_14 = local_14 + 3;
        }
      }
      else {
        *local_20 = (uint)local_d;
        local_20 = local_20 + 1;
        local_14 = local_14 + 1;
      }
    }
    WideString::WideString(&local_2c,local_24);
    src = &local_2c;
                    /* try { // try from 0809780b to 0809780f has its CatchHandler @ 08097812 */
    WideString::operator=(dest,src);
    WideString::~WideString(&local_2c,(int)src);
  }
  return true;
}

