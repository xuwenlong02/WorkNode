/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80696d4
// Name: CFileLogWriterInstance
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:13
// Evidence: ev_17baa4f4a36c8ede0add1bd8a6cf84759aec3342caf99a9f79cec4f43b482755
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

CFileLogWriter * CFileLogWriterInstance(void)

{
  int iVar1;
  
  if (CFileLogWriterInstance()::instance == '\0') {
    iVar1 = __cxa_guard_acquire(&CFileLogWriterInstance()::instance);
    if (iVar1 != 0) {
                    /* try { // try from 0806970a to 0806970e has its CatchHandler @ 0806973a */
      CFileLogWriter::CFileLogWriter(&CFileLogWriterInstance::lexical_block_0::instance);
      __cxa_guard_release(&CFileLogWriterInstance()::instance);
      __cxa_atexit(CFileLogWriter::~CFileLogWriter,
                   &CFileLogWriterInstance::lexical_block_0::instance,&__dso_handle);
    }
  }
  return &CFileLogWriterInstance::lexical_block_0::instance;
}

// Address: 0x8069768
// Name: CFLog::CFLog
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:26
// Evidence: ev_6afa683ed48e7ecbcbdecbd9dc299f42520dd8249404572d0545650c2de43a92
/* DWARF original prototype: void CFLog(CFLog * this, string * fileName) */

void __thiscall CFLog::CFLog(CFLog *this,string *fileName)

{
  char *__filename;
  FILE *pFVar1;
  
  this->_vptr_CFLog = (_func_int_varargs **)&PTR__CFLog_08154930;
  std::string::string(&this->fileName_);
                    /* try { // try from 08069797 to 080697b6 has its CatchHandler @ 080697da */
  std::string::operator=(&this->fileName_,fileName);
  __filename = (char *)std::string::c_str();
  pFVar1 = fopen(__filename,"ab");
  this->file_ = (FILE *)pFVar1;
  if (this->file_ == (FILE *)0x0) {
    this->file_ = stdout;
  }
  return;
}

// Address: 0x8069800
// Name: CFLog::~CFLog
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:43
// Evidence: ev_6d8acb99c538d9516cb7800fdc0a36fb49f943b9e065d063e2cc7267818aa1c9
/* WARNING: Removing unreachable block (ram,0x08069856) */
/* DWARF original prototype: void ~CFLog(CFLog * this, int __in_chrg) */

void __thiscall CFLog::~CFLog(CFLog *this,int __in_chrg)

{
  this->_vptr_CFLog = (_func_int_varargs **)&PTR__CFLog_08154930;
                    /* try { // try from 0806981a to 0806981e has its CatchHandler @ 08069821 */
  fclose((FILE *)this->file_);
  std::string::~string(&this->fileName_);
  return;
}

// Address: 0x8069868
// Name: CFLog::~CFLog
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:43
// Evidence: ev_4bc6566b9d73e230e2ad75c303afe239a82751a13f12f61678b6d74a9a2c4d8f
/* DWARF original prototype: void ~CFLog(CFLog * this, int __in_chrg) */

void __thiscall CFLog::~CFLog(CFLog *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~CFLog(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x8069886
// Name: CFLog::writeLog
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:56
// Evidence: ev_922624f23e34fdf4da7555e1eb084a250fdc8a37114012edd683d9697e9c7c07
/* DWARF original prototype: void writeLog(CFLog * this, tm * currTm, char * log, va_list args) */

void __thiscall CFLog::writeLog(CFLog *this,tm *currTm,char *log,va_list args)

{
  char local_e00c [28672];
  char local_700c [28676];
  
                    /* Unresolved local var: char[28672] bufferLog@[???]
                       Unresolved local var: char[28672] bufferLine@[???] */
  if (this->file_ != (FILE *)0x0) {
    vsprintf(local_700c,log,args);
    sprintf(local_e00c,"[%02d:%02d:%02d] %s",currTm->tm_hour,currTm->tm_min,currTm->tm_sec,
            local_700c);
    fprintf((FILE *)this->file_,"%s\r\n",local_e00c);
    fflush((FILE *)this->file_);
  }
  return;
}

// Address: 0x8069932
// Name: CFLog::writeLog
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:71
// Evidence: ev_f34c046cc98f4d5e0c94299462c5377749f4f8d4853f966d2444c24d241a1d1b
/* DWARF original prototype: void writeLog(CFLog * this, char * log, va_list args) */

void __thiscall CFLog::writeLog(CFLog *this,char *log,va_list args)

{
  char local_700c [28680];
  
                    /* Unresolved local var: char[28672] bufferLog@[???] */
  if (this->file_ != (FILE *)0x0) {
    vsprintf(local_700c,log,args);
    fprintf((FILE *)this->file_,"%s\r\n",local_700c);
    fflush((FILE *)this->file_);
  }
  return;
}

// Address: 0x8069994
// Name: CFileLogWriter::CFileLogWriter
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:93
// Evidence: ev_5e503e43bcb854de9edeb8a016243a833ae2dc4d807181dcdcb143c0a29979cc
/* DWARF original prototype: void CFileLogWriter(CFileLogWriter * this) */

void __thiscall CFileLogWriter::CFileLogWriter(CFileLogWriter *this)

{
  this->_vptr_CFileLogWriter = (_func_int_varargs **)&PTR__CFileLogWriter_08154920;
  std::
  map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
  ::map(&this->logs_);
  CMutex::CMutex(&this->lock_);
  return;
}

// Address: 0x80699c2
// Name: CFileLogWriter::~CFileLogWriter
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:104
// Evidence: ev_67701eee0055094a12c1d671947bd86412433c11a965fd691155dff16a0c3381
/* WARNING: Removing unreachable block (ram,0x080699f6) */
/* DWARF original prototype: void ~CFileLogWriter(CFileLogWriter * this, int __in_chrg) */

void __thiscall CFileLogWriter::~CFileLogWriter(CFileLogWriter *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  this->_vptr_CFileLogWriter = (_func_int_varargs **)&PTR__CFileLogWriter_08154920;
  CMutex::~CMutex(&this->lock_,in_stack_ffffffe8);
  std::
  map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
  ::~map(&this->logs_,in_stack_ffffffe8);
  return;
}

// Address: 0x8069a04
// Name: CFileLogWriter::~CFileLogWriter
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:104
// Evidence: ev_427b001edb9703d02c426d317ec9fa5a04d4832529c27250f0904979efb69a2b
/* DWARF original prototype: void ~CFileLogWriter(CFileLogWriter * this, int __in_chrg) */

void __thiscall CFileLogWriter::~CFileLogWriter(CFileLogWriter *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~CFileLogWriter(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x8069a22
// Name: CFileLogWriter::writeLog
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:116
// Evidence: ev_6e92d458e8b3b3c956b7caa0d6e0ab4993699a8ffa267f581a1d8539bf7b25d3
/* DWARF original prototype: void writeLog(CFileLogWriter * this, char * fileName, char * logMsg,
   ...) */

void __thiscall CFileLogWriter::writeLog(CFileLogWriter *this,char *fileName,char *logMsg,...)

{
  bool bVar1;
  pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*> *ppVar2
  ;
  CFLog *pCVar3;
  _Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
  *__x;
  tm *__x_00;
  undefined1 *puVar4;
  char local_2cc [256];
  char local_1cc [256];
  tm local_cc;
  tm local_a0;
  CFLog *local_74;
  undefined1 local_70 [16];
  string local_60;
  va_list local_5c;
  _Base_ptr local_58;
  CGuard<CMutex> local_54;
  allocator<char> local_4d;
  undefined1 local_4c [8];
  undefined1 local_44 [8];
  char local_3c;
  pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>
  local_38;
  pair<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*> local_30;
  tm *local_28;
  tm *local_24;
  CFLog *local_20;
  
                    /* Unresolved local var: CGuard<CMutex> auto1@[???]
                       Unresolved local var: time_t currTime@[???]
                       Unresolved local var: tm result@[???]
                       Unresolved local var: tm * currtm@[???]
                       Unresolved local var: va_list args@[???]
                       Unresolved local var: char[256] newTempFileName@[???]
                       Unresolved local var: string newFileName@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
                       itr@[???]
                       Unresolved local var: time_t prevtime@[???]
                       Unresolved local var: tm result2@[???]
                       Unresolved local var: tm * prevtm@[???]
                       Unresolved local var: char[256] prevTempFileName@[???]
                       Unresolved local var: string prevFileName@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
                       prev_itr@[???]
                       Unresolved local var: CFLog * newLog@[???] */
  CGuard<CMutex>::CGuard(&local_54,&this->lock_);
  local_58 = (_Base_ptr)time((time_t *)0x0);
  local_28 = localtime_r((time_t *)&local_58,&local_a0);
  local_5c = &stack0x00000010;
  sprintf(local_1cc,"%s%04d%02d%02d.log",fileName,local_28->tm_year + 0x76c,local_28->tm_mon + 1,
          local_28->tm_mday);
  std::allocator<char>::allocator();
                    /* try { // try from 08069ad6 to 08069ada has its CatchHandler @ 08069add */
  std::string::string(&local_60,local_1cc,(allocator *)&local_4d);
  std::allocator<char>::~allocator(&local_4d);
                    /* try { // try from 08069b17 to 08069b7d has its CatchHandler @ 08069dcc */
  std::
  map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
  ::find((map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
          *)(local_70 + 0xc),
         (basic_string<char,_std::char_traits<char>,_std::allocator<char>_> *)&this->logs_);
  std::
  map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
  ::end((map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
         *)local_4c);
  bVar1 = std::
          _Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
          ::operator!=((_Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
                        *)(local_70 + 0xc),
                       (_Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
                        *)local_4c);
  if (bVar1) {
                    /* Unresolved local var: CFLog * log@[???] */
    ppVar2 = std::
             _Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
             ::operator->((_Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
                           *)(local_70 + 0xc));
    local_20 = ppVar2->second;
    __x_00 = local_28;
    CFLog::writeLog(local_20,(tm *)local_28,logMsg,local_5c);
  }
  else {
    local_70._8_4_ = local_58 + -0x1518;
    local_24 = localtime_r((time_t *)(local_70 + 8),&local_cc);
    sprintf(local_2cc,"%s%04d%02d%02d.log",fileName,local_24->tm_year + 0x76c,local_24->tm_mon + 1,
            local_24->tm_mday);
    std::allocator<char>::allocator();
                    /* try { // try from 08069c0c to 08069c10 has its CatchHandler @ 08069c13 */
    std::string::string(local_70 + 4,local_2cc,(allocator *)(local_4c + 7));
    std::allocator<char>::~allocator((allocator<char> *)(local_4c + 7));
    puVar4 = local_70 + 4;
                    /* try { // try from 08069c4d to 08069cc1 has its CatchHandler @ 08069daa */
    std::
    map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
    ::find((map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
            *)local_70,
           (basic_string<char,_std::char_traits<char>,_std::allocator<char>_> *)&this->logs_);
    std::
    map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
    ::end((map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
           *)local_44);
    __x = (_Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
           *)local_44;
    bVar1 = std::
            _Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
            ::operator!=((_Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
                          *)local_70,__x);
    if (bVar1) {
      ppVar2 = std::
               _Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
               ::operator->((_Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
                             *)local_70);
      pCVar3 = ppVar2->second;
      if (pCVar3 != (CFLog *)0x0) {
        (*pCVar3->_vptr_CFLog[1])(pCVar3,__x,puVar4);
      }
      std::
      map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
      ::erase(&this->logs_,
              (_Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
               )local_70._0_4_);
    }
    pCVar3 = operator_new(0xc);
                    /* try { // try from 08069cd0 to 08069cd4 has its CatchHandler @ 08069cd7 */
    CFLog::CFLog(pCVar3,&local_60);
    local_74 = pCVar3;
                    /* try { // try from 08069d05 to 08069d09 has its CatchHandler @ 08069daa */
    std::make_pair<std::string&,_CFLog*&>(&local_30,&local_60,&local_74);
                    /* try { // try from 08069d1a to 08069d1e has its CatchHandler @ 08069d64 */
    std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>
    ::pair<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>
              (&local_38,&local_30);
    __x_00 = (tm *)&this->logs_;
                    /* try { // try from 08069d36 to 08069d3a has its CatchHandler @ 08069d4f */
    std::
    map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
    ::insert((map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
              *)(local_44 + 4),
             (pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>
              *)__x_00);
                    /* try { // try from 08069d48 to 08069d4c has its CatchHandler @ 08069d64 */
    std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>
    ::~pair(&local_38,(int)__x_00);
                    /* try { // try from 08069d7f to 08069da7 has its CatchHandler @ 08069daa */
    std::pair<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>::~pair
              (&local_30,(int)__x_00);
    if (local_3c != '\0') {
      __x_00 = local_28;
      CFLog::writeLog(local_74,(tm *)local_28,logMsg,local_5c);
    }
                    /* try { // try from 08069dc5 to 08069dc9 has its CatchHandler @ 08069dcc */
    std::string::~string(local_70 + 4);
  }
                    /* try { // try from 08069de7 to 08069deb has its CatchHandler @ 08069dee */
  std::string::~string(&local_60);
  CGuard<CMutex>::~CGuard(&local_54,(int)__x_00);
  return;
}

// Address: 0x8069e20
// Name: CFileLogWriter::writeRawLog
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:174
// Evidence: ev_561ed26eff5f5252d8dc1735d6db6c8244e43d74254aa4f863f192737209287c
/* DWARF original prototype: void writeRawLog(CFileLogWriter * this, char * fileName, char * logMsg,
   ...) */

void __thiscall CFileLogWriter::writeRawLog(CFileLogWriter *this,char *fileName,char *logMsg,...)

{
  bool bVar1;
  pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*> *ppVar2
  ;
  CFLog *pCVar3;
  _Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
  *__x;
  MAP_FILE_LOG *__x_00;
  undefined1 *puVar4;
  char local_2cc [256];
  char local_1cc [256];
  tm local_cc;
  tm local_a0;
  CFLog *local_74;
  undefined1 local_70 [16];
  string local_60;
  va_list local_5c;
  _Base_ptr local_58;
  CGuard<CMutex> local_54;
  allocator<char> local_4d;
  undefined1 local_4c [8];
  undefined1 local_44 [8];
  char local_3c;
  pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>
  local_38;
  pair<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*> local_30;
  tm *local_28;
  tm *local_24;
  CFLog *local_20;
  
                    /* Unresolved local var: CGuard<CMutex> auto1@[???]
                       Unresolved local var: time_t currTime@[???]
                       Unresolved local var: tm result@[???]
                       Unresolved local var: tm * currtm@[???]
                       Unresolved local var: va_list args@[???]
                       Unresolved local var: char[256] newTempFileName@[???]
                       Unresolved local var: string newFileName@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
                       itr@[???]
                       Unresolved local var: time_t prevtime@[???]
                       Unresolved local var: tm result2@[???]
                       Unresolved local var: tm * prevtm@[???]
                       Unresolved local var: char[256] prevTempFileName@[???]
                       Unresolved local var: string prevFileName@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
                       prev_itr@[???]
                       Unresolved local var: CFLog * newLog@[???] */
  CGuard<CMutex>::CGuard(&local_54,&this->lock_);
  local_58 = (_Base_ptr)time((time_t *)0x0);
  local_28 = localtime_r((time_t *)&local_58,&local_a0);
  local_5c = &stack0x00000010;
  sprintf(local_1cc,"%s%04d%02d%02d.log",fileName,local_28->tm_year + 0x76c,local_28->tm_mon + 1,
          local_28->tm_mday);
  std::allocator<char>::allocator();
                    /* try { // try from 08069ed4 to 08069ed8 has its CatchHandler @ 08069edb */
  std::string::string(&local_60,local_1cc,(allocator *)&local_4d);
  std::allocator<char>::~allocator(&local_4d);
                    /* try { // try from 08069f15 to 08069f74 has its CatchHandler @ 0806a1bc */
  std::
  map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
  ::find((map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
          *)(local_70 + 0xc),
         (basic_string<char,_std::char_traits<char>,_std::allocator<char>_> *)&this->logs_);
  std::
  map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
  ::end((map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
         *)local_4c);
  bVar1 = std::
          _Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
          ::operator!=((_Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
                        *)(local_70 + 0xc),
                       (_Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
                        *)local_4c);
  if (bVar1) {
                    /* Unresolved local var: CFLog * log@[???] */
    ppVar2 = std::
             _Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
             ::operator->((_Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
                           *)(local_70 + 0xc));
    local_20 = ppVar2->second;
    CFLog::writeLog(local_20,logMsg,local_5c);
  }
  else {
    local_70._8_4_ = local_58 + -0x1518;
    local_24 = localtime_r((time_t *)(local_70 + 8),&local_cc);
    sprintf(local_2cc,"%s%04d%02d%02d.log",fileName,local_24->tm_year + 0x76c,local_24->tm_mon + 1,
            local_24->tm_mday);
    std::allocator<char>::allocator();
                    /* try { // try from 0806a003 to 0806a007 has its CatchHandler @ 0806a00a */
    std::string::string(local_70 + 4,local_2cc,(allocator *)(local_4c + 7));
    std::allocator<char>::~allocator((allocator<char> *)(local_4c + 7));
    puVar4 = local_70 + 4;
                    /* try { // try from 0806a044 to 0806a0b8 has its CatchHandler @ 0806a19a */
    std::
    map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
    ::find((map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
            *)local_70,
           (basic_string<char,_std::char_traits<char>,_std::allocator<char>_> *)&this->logs_);
    std::
    map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
    ::end((map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
           *)local_44);
    __x = (_Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
           *)local_44;
    bVar1 = std::
            _Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
            ::operator!=((_Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
                          *)local_70,__x);
    if (bVar1) {
      ppVar2 = std::
               _Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
               ::operator->((_Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
                             *)local_70);
      pCVar3 = ppVar2->second;
      if (pCVar3 != (CFLog *)0x0) {
        (*pCVar3->_vptr_CFLog[1])(pCVar3,__x,puVar4);
      }
      std::
      map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
      ::erase(&this->logs_,
              (_Rb_tree_iterator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>
               )local_70._0_4_);
    }
    pCVar3 = operator_new(0xc);
                    /* try { // try from 0806a0c7 to 0806a0cb has its CatchHandler @ 0806a0ce */
    CFLog::CFLog(pCVar3,&local_60);
    local_74 = pCVar3;
                    /* try { // try from 0806a0fc to 0806a100 has its CatchHandler @ 0806a19a */
    std::make_pair<std::string&,_CFLog*&>(&local_30,&local_60,&local_74);
                    /* try { // try from 0806a111 to 0806a115 has its CatchHandler @ 0806a15b */
    std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>
    ::pair<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>
              (&local_38,&local_30);
    __x_00 = &this->logs_;
                    /* try { // try from 0806a12d to 0806a131 has its CatchHandler @ 0806a146 */
    std::
    map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
    ::insert((map<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*,_std::less<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::allocator<std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>_>_>
              *)(local_44 + 4),
             (pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>
              *)__x_00);
                    /* try { // try from 0806a13f to 0806a143 has its CatchHandler @ 0806a15b */
    std::pair<const_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>
    ::~pair(&local_38,(int)__x_00);
                    /* try { // try from 0806a176 to 0806a197 has its CatchHandler @ 0806a19a */
    std::pair<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_CFLog*>::~pair
              (&local_30,(int)__x_00);
    if (local_3c != '\0') {
      CFLog::writeLog(local_74,logMsg,local_5c);
      __x_00 = (MAP_FILE_LOG *)logMsg;
    }
    logMsg = (char *)__x_00;
                    /* try { // try from 0806a1b5 to 0806a1b9 has its CatchHandler @ 0806a1bc */
    std::string::~string(local_70 + 4);
  }
                    /* try { // try from 0806a1d7 to 0806a1db has its CatchHandler @ 0806a1de */
  std::string::~string(&local_60);
  CGuard<CMutex>::~CGuard(&local_54,(int)logMsg);
  return;
}

// Address: 0x806a210
// Name: CMyFileLog::CMyFileLog
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:241
// Evidence: ev_aebd03d73ae7ebab57ca788864bb76cb7804e8a44b3ae2522eaf45c2e829bd5e
/* DWARF original prototype: void CMyFileLog(CMyFileLog * this, char * _function, int _line) */

void __thiscall CMyFileLog::CMyFileLog(CMyFileLog *this,char *_function,int _line)

{
  this->pFuncName = _function;
  this->LineNo = _line;
  return;
}

// Address: 0x806a226
// Name: CToolFileLog::CToolFileLog
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:247
// Evidence: ev_826f9e0db4c90c0620641c2e9c6cb379306ee1bc16724213335a47946ea60d04
/* DWARF original prototype: void CToolFileLog(CToolFileLog * this, char * _function, int _line) */

void __thiscall CToolFileLog::CToolFileLog(CToolFileLog *this,char *_function,int _line)

{
  this->pFuncName = _function;
  this->LineNo = _line;
  return;
}

// Address: 0x806a23c
// Name: CMyFileLog::operator()
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:261
// Evidence: ev_c8a3726a7232517a91a0ba6e9be985db9ca4a556320e8860c039f34f9d8a825c
/* DWARF original prototype: void operator()(CMyFileLog * this, char * filename, char * format, ...)
    */

void __thiscall CMyFileLog::operator()(CMyFileLog *this,char *filename,char *format,...)

{
  size_t sVar1;
  CFileLogWriter *this_00;
  char local_7010 [28672];
  undefined1 *local_10;
  
                    /* Unresolved local var: char[28672] buff@[???]
                       Unresolved local var: va_list args@[???] */
  memset(local_7010,0,0x7000);
  sprintf(local_7010,"%s(%d): ",this->pFuncName,this->LineNo);
  local_10 = &stack0x00000010;
  sVar1 = strlen(local_7010);
  vsprintf(local_7010 + sVar1,format,&stack0x00000010);
  this_00 = CFileLogWriterInstance();
  CFileLogWriter::writeLog(this_00,filename,local_7010);
  return;
}

// Address: 0x806a2ea
// Name: CToolFileLog::operator()
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:275
// Evidence: ev_12b2492444c0f33c828c8a58d6be0c713e319e8043eb4c3dd58bb17498d88ebf
/* DWARF original prototype: void operator()(CToolFileLog * this, char * filename, int no, char *
   format, ...) */

void __thiscall CToolFileLog::operator()(CToolFileLog *this,char *filename,int no,char *format,...)

{
  size_t sVar1;
  CFileLogWriter *pCVar2;
  int iVar3;
  char *pcVar4;
  byte bVar5;
  char local_e110 [28672];
  char local_7110 [28672];
  char local_110 [256];
  undefined1 *local_10;
  
  bVar5 = 0;
                    /* Unresolved local var: char[28672] buff@[???]
                       Unresolved local var: char[28672] argsbuff@[???]
                       Unresolved local var: char[256] fbuff@[???]
                       Unresolved local var: va_list args@[???] */
  memset(local_7110,0,0x7000);
  memset(local_e110,0,0x7000);
  pcVar4 = local_110;
  for (iVar3 = 0x40; iVar3 != 0; iVar3 = iVar3 + -1) {
    pcVar4[0] = '\0';
    pcVar4[1] = '\0';
    pcVar4[2] = '\0';
    pcVar4[3] = '\0';
    pcVar4 = pcVar4 + ((uint)bVar5 * -2 + 1) * 4;
  }
  sprintf(local_7110,"%s(%d): ",this->pFuncName,this->LineNo);
  local_10 = &stack0x00000014;
  vsprintf(local_e110,format,local_10);
  sVar1 = strlen(local_7110);
  strcat(local_7110 + sVar1,local_e110);
  if (no == -1) {
    pCVar2 = CFileLogWriterInstance();
    CFileLogWriter::writeLog(pCVar2,filename,local_7110);
  }
  else {
    sprintf(local_110,"%s_%02d_",filename,no);
    pCVar2 = CFileLogWriterInstance();
    CFileLogWriter::writeLog(pCVar2,local_110,local_7110);
  }
  return;
}

// Address: 0x806a434
// Name: CMyRawFileLog::operator()
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:301
// Evidence: ev_4b27bdae0f2cc39a8ef60f4aa67886f98d74360dff2dd61ea823757fed941df3
/* DWARF original prototype: void operator()(CMyRawFileLog * this, char * filename, char * format,
   ...) */

void __thiscall CMyRawFileLog::operator()(CMyRawFileLog *this,char *filename,char *format,...)

{
  CFileLogWriter *this_00;
  char local_7010 [28672];
  undefined1 *local_10;
  
                    /* Unresolved local var: char[28672] buff@[???]
                       Unresolved local var: va_list args@[???] */
  memset(local_7010,0,0x7000);
  local_10 = &stack0x00000010;
  vsprintf(local_7010,format,local_10);
  this_00 = CFileLogWriterInstance();
  CFileLogWriter::writeRawLog(this_00,filename,local_7010);
  return;
}

// Address: 0x806a49e
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:310
// Evidence: ev_3d47a53410407f36c1e4f6780fd67ab8110f941515ee0774b58e23339f63a392
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x806a4de
// Name: _GLOBAL__I__Z22CFileLogWriterInstancev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/DNFFileLog.cpp:310
// Evidence: ev_cc0924328975549204a23cf0477579e31ac0a7f2af92d41c04e417c20810824b
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__Z22CFileLogWriterInstancev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

