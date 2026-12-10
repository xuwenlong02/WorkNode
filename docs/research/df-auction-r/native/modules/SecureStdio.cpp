/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80961c4
// Name: ss_sprintf
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/SecureStdio.cpp:12
// Evidence: ev_c519f27e10b92bb048d6e3238cbe61b7083d48d21565e25f41aaf0459a6cb4ce
int ss_sprintf(char *buffer,size_t count,char *format,...)

{
  int iVar1;
  
                    /* Unresolved local var: va_list args@[???]
                       Unresolved local var: int ret@[???] */
  iVar1 = ss_vsprintf(buffer,count,format,&stack0x00000010);
  return iVar1;
}

// Address: 0x80961f8
// Name: ss_vsprintf
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/SecureStdio.cpp:25
// Evidence: ev_66b1483787c8a8523d5e0d5463c65bdcd0854f4f6f0c522ac2406474e16bc88a
int ss_vsprintf(char *buffer,size_t count,char *format,va_list ap)

{
  int iVar1;
  
                    /* Unresolved local var: int ret@[???] */
  if (buffer == (char *)0x0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("buffer != 0","../../Include/Core/SecureStdio.cpp",0x1a,
                  "int ss_vsprintf(char*, size_t, const char*, char*)");
  }
  if (count == 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("count > 0","../../Include/Core/SecureStdio.cpp",0x1b,
                  "int ss_vsprintf(char*, size_t, const char*, char*)");
  }
  if (format == (char *)0x0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("format != 0","../../Include/Core/SecureStdio.cpp",0x1c,
                  "int ss_vsprintf(char*, size_t, const char*, char*)");
  }
  iVar1 = vsnprintf(buffer,count,format,ap);
  if ((int)count <= iVar1) {
    *buffer = '\0';
                    /* WARNING: Subroutine does not return */
    __assert_fail("false","../../Include/Core/SecureStdio.cpp",0x22,
                  "int ss_vsprintf(char*, size_t, const char*, char*)");
  }
  return iVar1;
}

// Address: 0x80962d6
// Name: ss_swprintf
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/SecureStdio.cpp:41
// Evidence: ev_4c3dbaa04810752c5b9bb07b383130844f6761f10cdbaea9ec839dce39a6b58d
int ss_swprintf(wchar_t *buffer,size_t count,wchar_t *format,...)

{
  int iVar1;
  
                    /* Unresolved local var: va_list args@[???]
                       Unresolved local var: int ret@[???] */
  iVar1 = ss_vswprintf(buffer,count,format,&stack0x00000010);
  return iVar1;
}

// Address: 0x809630a
// Name: ss_vswprintf
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/SecureStdio.cpp:50
// Evidence: ev_3f3b58b3ebcf5cec6f630f1c0817fe344b2d71c7a8ae9f7d04a07da7f657f343
int ss_vswprintf(wchar_t *buffer,size_t count,wchar_t *format,va_list ap)

{
  int iVar1;
  
                    /* Unresolved local var: int ret@[???] */
  if (buffer == (wchar_t *)0x0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("buffer != 0","../../Include/Core/SecureStdio.cpp",0x33,
                  "int ss_vswprintf(wchar_t*, size_t, const wchar_t*, char*)");
  }
  if (count == 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("count > 0","../../Include/Core/SecureStdio.cpp",0x34,
                  "int ss_vswprintf(wchar_t*, size_t, const wchar_t*, char*)");
  }
  if (format == (wchar_t *)0x0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("format != 0","../../Include/Core/SecureStdio.cpp",0x35,
                  "int ss_vswprintf(wchar_t*, size_t, const wchar_t*, char*)");
  }
  iVar1 = vswprintf(buffer,count,format,ap);
  if ((-1 < iVar1) && (iVar1 < (int)count)) {
    return iVar1;
  }
  *buffer = L'\0';
                    /* WARNING: Subroutine does not return */
  __assert_fail("false","../../Include/Core/SecureStdio.cpp",0x3b,
                "int ss_vswprintf(wchar_t*, size_t, const wchar_t*, char*)");
}

// Address: 0x80963f1
// Name: ss_strcpy
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/SecureStdio.cpp:66
// Evidence: ev_45a3694c331cad1bce7b01b1a564fb7f66b7ab1bbcf80e87f10690f713e872bf
int ss_strcpy(char *dest,size_t count,char *src)

{
  size_t sVar1;
  
                    /* Unresolved local var: int len@[???] */
  if (dest == (char *)0x0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("dest != 0","../../Include/Core/SecureStdio.cpp",0x43,
                  "int ss_strcpy(char*, size_t, const char*)");
  }
  if (count == 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("count > 0","../../Include/Core/SecureStdio.cpp",0x44,
                  "int ss_strcpy(char*, size_t, const char*)");
  }
  if (src == (char *)0x0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("src != 0","../../Include/Core/SecureStdio.cpp",0x45,
                  "int ss_strcpy(char*, size_t, const char*)");
  }
  sVar1 = strlen(src);
  if ((int)count <= (int)sVar1) {
    *dest = '\0';
                    /* WARNING: Subroutine does not return */
    __assert_fail("false","../../Include/Core/SecureStdio.cpp",0x4b,
                  "int ss_strcpy(char*, size_t, const char*)");
  }
  memcpy(dest,src,sVar1 + 1);
  return 0;
}

// Address: 0x80964d8
// Name: ss_wcscpy
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/SecureStdio.cpp:84
// Evidence: ev_5b28b8d2e4c322371d35172c5a2939c4b80a611126b341b1f49855ac9b74a6ae
int ss_wcscpy(wchar_t *dest,size_t count,wchar_t *src)

{
  size_t sVar1;
  
                    /* Unresolved local var: int len@[???] */
  if (dest == (wchar_t *)0x0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("dest != 0","../../Include/Core/SecureStdio.cpp",0x55,
                  "int ss_wcscpy(wchar_t*, size_t, const wchar_t*)");
  }
  if (count == 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("count > 0","../../Include/Core/SecureStdio.cpp",0x56,
                  "int ss_wcscpy(wchar_t*, size_t, const wchar_t*)");
  }
  if (src == (wchar_t *)0x0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("src != 0","../../Include/Core/SecureStdio.cpp",0x57,
                  "int ss_wcscpy(wchar_t*, size_t, const wchar_t*)");
  }
  sVar1 = wcslen(src);
  if ((int)count <= (int)sVar1) {
    *dest = L'\0';
                    /* WARNING: Subroutine does not return */
    __assert_fail("false","../../Include/Core/SecureStdio.cpp",0x5d,
                  "int ss_wcscpy(wchar_t*, size_t, const wchar_t*)");
  }
  memcpy(dest,src,(sVar1 + 1) * 4);
  return 0;
}

// Address: 0x80965c5
// Name: ss_strcat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/SecureStdio.cpp:102
// Evidence: ev_3acc4b75be86304c65218b214e3ba5500760dc915d84d773a270eaf664a7a43b
int ss_strcat(char *dest,size_t count,char *src)

{
  size_t sVar1;
  size_t sVar2;
  
                    /* Unresolved local var: int dlen@[???]
                       Unresolved local var: int slen@[???] */
  if (dest == (char *)0x0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("dest != 0","../../Include/Core/SecureStdio.cpp",0x67,
                  "int ss_strcat(char*, size_t, const char*)");
  }
  if (count == 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("count > 0","../../Include/Core/SecureStdio.cpp",0x68,
                  "int ss_strcat(char*, size_t, const char*)");
  }
  if (src == (char *)0x0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("src != 0","../../Include/Core/SecureStdio.cpp",0x69,
                  "int ss_strcat(char*, size_t, const char*)");
  }
  sVar1 = strlen(dest);
  sVar2 = strlen(src);
  if ((int)count <= (int)(sVar1 + sVar2)) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("false","../../Include/Core/SecureStdio.cpp",0x6f,
                  "int ss_strcat(char*, size_t, const char*)");
  }
  memcpy(dest + sVar1,src,sVar2 + 1);
  return 0;
}

// Address: 0x80966c1
// Name: ss_wcscat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/SecureStdio.cpp:120
// Evidence: ev_2f322bb69d882bdebe3d9dab6eb41d1425e95c34b3e130876817755392005178
int ss_wcscat(wchar_t *dest,size_t count,wchar_t *src)

{
  size_t sVar1;
  size_t sVar2;
  
                    /* Unresolved local var: int dlen@[???]
                       Unresolved local var: int slen@[???] */
  if (dest == (wchar_t *)0x0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("dest != 0","../../Include/Core/SecureStdio.cpp",0x79,
                  "int ss_wcscat(wchar_t*, size_t, const wchar_t*)");
  }
  if (count == 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("count > 0","../../Include/Core/SecureStdio.cpp",0x7a,
                  "int ss_wcscat(wchar_t*, size_t, const wchar_t*)");
  }
  if (src == (wchar_t *)0x0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("src != 0","../../Include/Core/SecureStdio.cpp",0x7b,
                  "int ss_wcscat(wchar_t*, size_t, const wchar_t*)");
  }
  sVar1 = wcslen(dest);
  sVar2 = wcslen(src);
  if ((int)count <= (int)(sVar1 + sVar2)) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("false","../../Include/Core/SecureStdio.cpp",0x81,
                  "int ss_wcscat(wchar_t*, size_t, const wchar_t*)");
  }
  memcpy(dest + sVar1,src,(sVar2 + 1) * 4);
  return 0;
}

