/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80b97e0
// Name: nsl::Exception::Exception
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Exception.cpp:6
// Evidence: ev_748b568a03ecb3ddde508620b23372d8fedc0dc259e7341bd79f9bec86f8f687
/* DWARF original prototype: void Exception(Exception * this, int iErrorCode) */

void __thiscall nsl::Exception::Exception(Exception *this,int iErrorCode)

{
  this->iErrorCode_ = iErrorCode;
  this->nLine_ = 0;
  this->szFunctionNameA_ = (char *)0x0;
  this->szErrorMsg_[0] = '\0';
  return;
}

// Address: 0x80b980c
// Name: nsl::Exception::Exception
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Exception.cpp:12
// Evidence: ev_b7f904b053e4a01681e46e2e49898e966e9295329467096b6c6f98ce545e6033
/* DWARF original prototype: void Exception(Exception * this, char * szFunctionNameA, int nLine) */

void __thiscall nsl::Exception::Exception(Exception *this,char *szFunctionNameA,int nLine)

{
  this->iErrorCode_ = 0;
  this->nLine_ = nLine;
  this->szFunctionNameA_ = szFunctionNameA;
  this->szErrorMsg_[0] = '\0';
  return;
}

// Address: 0x80b9836
// Name: nsl::Exception::Exception
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Exception.cpp:18
// Evidence: ev_65fabf1eee6fa5e07b88cdb36c19b1e15e98281b45df8b2bbd760ce35da291f5
/* DWARF original prototype: void Exception(Exception * this, char * szFunctionNameA, int nLine, int
   iErrorCode) */

void __thiscall
nsl::Exception::Exception(Exception *this,char *szFunctionNameA,int nLine,int iErrorCode)

{
  this->iErrorCode_ = iErrorCode;
  this->nLine_ = nLine;
  this->szFunctionNameA_ = szFunctionNameA;
  return;
}

// Address: 0x80b9858
// Name: nsl::Exception::Exception
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Exception.cpp:23
// Evidence: ev_df8cc7d96f444749b45961e7a1f314f461e6cdbd88c502d1a4a85e272c919f72
/* DWARF original prototype: void Exception(Exception * this, char * szErrorMsg) */

void __thiscall nsl::Exception::Exception(Exception *this,char *szErrorMsg)

{
  this->iErrorCode_ = 0;
  this->nLine_ = 0;
  this->szFunctionNameA_ = (char *)0x0;
  return;
}

// Address: 0x80b987e
// Name: nsl::Exception::Exception
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Exception.cpp:28
// Evidence: ev_d73e6a4594480c46ddba1c6857b2e95449909b3ec22ca47487f2e18af881b8f8
/* DWARF original prototype: void Exception(Exception * this, int iErrorCode, char * szMessage, ...)
    */

void __thiscall nsl::Exception::Exception(Exception *this,int iErrorCode,char *szMessage,...)

{
  this->iErrorCode_ = iErrorCode;
  this->nLine_ = 0;
  this->szFunctionNameA_ = (char *)0x0;
                    /* Unresolved local var: va_list args@[???] */
  vsprintf(this->szErrorMsg_,szMessage,&stack0x00000010);
  return;
}

// Address: 0x80b98c8
// Name: nsl::Exception::Exception
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Exception.cpp:42
// Evidence: ev_7426b3b0c0165b3b13ceb908a8a917f5c6f5480902e3d1536a2b9c830e321874
/* DWARF original prototype: void Exception(Exception * this, char * szFunctionNameA, int nLine,
   char * szMessage, ...) */

void __thiscall
nsl::Exception::Exception(Exception *this,char *szFunctionNameA,int nLine,char *szMessage,...)

{
  this->nLine_ = nLine;
  this->szFunctionNameA_ = szFunctionNameA;
                    /* Unresolved local var: va_list args@[???] */
  vsprintf(this->szErrorMsg_,szMessage,&stack0x00000014);
  return;
}

// Address: 0x80b9907
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Exception.cpp:56
// Evidence: ev_ba4692aeffe3355163948467c1a599cd28daed8ac00f1d2bcee6b2eedfc476fe
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x80b9947
// Name: _GLOBAL__I__ZN3nsl9ExceptionC2Ei
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Exception.cpp:56
// Evidence: ev_5c2c7a46281043d528a1129b8bc03e97c8add71f648d33491c54aea84a8181ee
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl9ExceptionC2Ei(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

