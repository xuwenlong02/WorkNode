/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80b5614
// Name: nsl::Token::Token
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Token.cpp:10
// Evidence: ev_d243850935c31c08cf19cbb9c03a919cd30e7d8113bfec80c7b32af4a935a815
/* DWARF original prototype: void Token(Token * this) */

void __thiscall nsl::Token::Token(Token *this)

{
  this->n_token = 0;
  memset(this->seps,0,0x32);
  builtin_strncpy(this->seps," =\t\x01",5);
  return;
}

// Address: 0x80b5666
// Name: nsl::Token::~Token
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Token.cpp:23
// Evidence: ev_b05f0e2f12aef687fbd396128581029711952215d3b84314d5eb2822a8cec915
/* DWARF original prototype: void ~Token(Token * this, int __in_chrg) */

void __thiscall nsl::Token::~Token(Token *this,int __in_chrg)

{
  return;
}

// Address: 0x80b566c
// Name: nsl::Token::get_token
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Token.cpp:28
// Evidence: ev_2200429337f949b58aa8fbcc1dce0a8d8260a525097b48c140378e6a98867100
/* DWARF original prototype: bool get_token(Token * this, char * str, int size) */

bool __thiscall nsl::Token::get_token(Token *this,char *str,int size)

{
  int iVar1;
  bool bVar2;
  char *__dest;
  char *pcVar3;
  char *local_14;
  size_t local_10;
  
                    /* Unresolved local var: char * temp@[???]
                       Unresolved local var: char * token@[???] */
  if (size < 1) {
    bVar2 = false;
  }
  else {
    __dest = operator_new__(size + 1);
    if (__dest == (char *)0x0) {
                    /* WARNING: Subroutine does not return */
      __assert_fail("temp","Token.cpp",0x20,"bool nsl::Token::get_token(char*, int)");
    }
    memset(__dest,0,size + 1);
    strncpy(__dest,str,size);
    this->n_token = 0;
    local_14 = strtok(__dest,this->seps);
    while( true ) {
      if ((local_14 == (char *)0x0) || (0xff < this->n_token)) {
        bVar2 = false;
      }
      else {
        bVar2 = true;
      }
      if (!bVar2) break;
                    /* Unresolved local var: int nToken_size@[???] */
      local_10 = strlen(local_14);
      if (0x800 < (int)local_10) {
        local_10 = 0x800;
      }
      iVar1 = this->n_token;
      pcVar3 = operator_new__(local_10 + 1);
      this->m_token[iVar1] = pcVar3;
      memset(this->m_token[this->n_token],0,local_10 + 1);
      strncpy(this->m_token[this->n_token],local_14,local_10);
      this->n_token = this->n_token + 1;
      local_14 = strtok((char *)0x0,this->seps);
    }
    if (__dest != (char *)0x0) {
      operator_delete__(__dest);
    }
    bVar2 = true;
  }
  return bVar2;
}

// Address: 0x80b5810
// Name: nsl::Token::get_context
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Token.cpp:65
// Evidence: ev_051633f25f2b5bae075c486e59db477015f2df515644a1045a6e1b973d9e58f6
/* DWARF original prototype: char * get_context(Token * this, int idx0) */

char * __thiscall nsl::Token::get_context(Token *this,int idx0)

{
  if ((-1 < idx0) && (idx0 < 0x100)) {
    return this->m_token[idx0];
  }
                    /* WARNING: Subroutine does not return */
  __assert_fail("idx0>=0 && idx0<MAX_TOKEN","Token.cpp",0x42,"char* nsl::Token::get_context(int)");
}

// Address: 0x80b5858
// Name: nsl::Token::free_token
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Token.cpp:71
// Evidence: ev_ba5368484374d89a825bc90e03d02f5e0915594bb3bdd1d60cacf09f2c23e811
/* DWARF original prototype: void free_token(Token * this, int idx0) */

void __thiscall nsl::Token::free_token(Token *this,int idx0)

{
  if ((-1 < idx0) && (idx0 < 0x100)) {
    if (this->m_token[idx0] != (char *)0x0) {
      operator_delete__(this->m_token[idx0]);
    }
    this->n_token = 0;
    return;
  }
                    /* WARNING: Subroutine does not return */
  __assert_fail("idx0>=0 && idx0<MAX_TOKEN","Token.cpp",0x48,"void nsl::Token::free_token(int)");
}

// Address: 0x80b58c2
// Name: nsl::Token::get_n_token
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Token.cpp:80
// Evidence: ev_4387f268ea553adb4287c5e043da20adf3c6879336bb0f4976947cc24c13ac31
/* DWARF original prototype: int get_n_token(Token * this) */

int __thiscall nsl::Token::get_n_token(Token *this)

{
  return this->n_token;
}

// Address: 0x80b58cc
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Token.cpp:84
// Evidence: ev_4ed61825d30cee9236f86fc9cc825545943a8cc2ef73423ed58a2c2f7fac333c
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x80b590c
// Name: _GLOBAL__I__ZN3nsl5TokenC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Token.cpp:84
// Evidence: ev_a2cb84f026a5a3eb65ce6a996b7d8d10f5a92be7604b8e55cbb8fdd8ff77d799
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl5TokenC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

