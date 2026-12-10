/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x8091248
// Name: StatisticsCollector::LoggingPerSec
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/StatisticsCollector.cpp:96
// Evidence: ev_e0cbe6849c9e37167078516761faa9ecf424bb8cccf3bdd3e41793bf0e2486fc
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void LoggingPerSec(StatisticsCollector * this) */

void __thiscall StatisticsCollector::LoggingPerSec(StatisticsCollector *this)

{
  TraceLog *pTVar1;
  int iVar2;
  int *piVar3;
  char *pcVar4;
  FILE *pFVar5;
  NSLDBThread *pNVar6;
  size_t sVar7;
  WorkThread *pWVar8;
  size_t sVar9;
  size_t sVar10;
  int iVar11;
  int iVar12;
  int iVar13;
  int iVar14;
  int iVar15;
  int iVar16;
  char (*pacVar17) [512];
  stat local_7c;
  uint local_24;
  uint local_20;
  
                    /* Unresolved local var: stat st@[???] */
  if ((this->mpDayFileName[0] == '\0') || (this->mpSecFileName[0] == '\0')) {
    pTVar1 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar1,7,
               "StatisticsCollector::LoggingPerSec(), you must call SetLogFileName() first.");
  }
  else {
    SetTimeToNow(this);
    iVar2 = stat(this->mpSecFileName,&local_7c);
    if (iVar2 < 0) {
      piVar3 = __errno_location();
      if (*piVar3 != 2) {
        piVar3 = __errno_location();
        iVar2 = *piVar3;
        piVar3 = __errno_location();
        pcVar4 = strerror(*piVar3);
        pTVar1 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog
                  (pTVar1,7,"StatisticsCollector::LoggingPerSec(), stat() errmsg[%s(%d)] [%s]",
                   pcVar4,iVar2,this->mpSecFileName);
        return;
      }
    }
    else if (0x1388000 < (uint)local_7c.st_size) {
      backupLogFile(this,false);
    }
    iVar2 = stat(this->mpDayFileName,&local_7c);
    if (iVar2 < 0) {
      piVar3 = __errno_location();
      if (*piVar3 != 2) {
        piVar3 = __errno_location();
        iVar2 = *piVar3;
        piVar3 = __errno_location();
        pcVar4 = strerror(*piVar3);
        pTVar1 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog
                  (pTVar1,7,"StatisticsCollector::LoggingPerSec(), stat() errmsg[%s(%d)] [%s]",
                   pcVar4,iVar2,this->mpDayFileName);
        return;
      }
    }
    else if (0x1388000 < (uint)local_7c.st_size) {
      backupLogFile(this,true);
    }
    pFVar5 = fopen(this->mpSecFileName,"a+");
    this->mpLogFile = (FILE *)pFVar5;
    if (this->mpLogFile == (FILE *)0x0) {
      pTVar1 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar1,8,"StatisticsCollector::LoggingPerSec(), mpSecFileName fopen failed = %s",
                 this->mpSecFileName);
    }
    else {
      pNVar6 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
      iVar2 = pNVar6->mQueueSize;
      pNVar6 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
      sVar7 = nsl::NSLDBThread::GetTransactionCntPerSec(pNVar6);
      pWVar8 = nsl::Threads::getWorkThread(&nsl::pApp->super_Threads,0);
      sVar9 = nsl::WorkThread::GetQueueSizeNoLock(pWVar8);
      pWVar8 = nsl::Threads::getWorkThread(&nsl::pApp->super_Threads,0);
      sVar10 = nsl::WorkThread::GetTransactionCntPerSec(pWVar8);
      iVar11 = GetSec(this);
      iVar12 = GetMin(this);
      iVar13 = GetHour(this);
      iVar14 = GetDay(this);
      iVar15 = GetMonth(this);
      iVar16 = GetYear(this);
      sprintf(LoggingPerSec::lexical_block_0::szLog,
              "[%02d%02d%02d_%02d:%02d:%02d] net_tr[%4d,%4d] db_tr[%4d,%4d]\n",iVar16,iVar15,iVar14,
              iVar13,iVar12,iVar11,sVar10,sVar9,sVar7,iVar2);
      LoggingPerSec::lexical_block_0::szLogLen = strlen(LoggingPerSec::lexical_block_0::szLog);
      LoggingPerSec::lexical_block_0::write_len =
           fwrite(LoggingPerSec::lexical_block_0::szLog,1,LoggingPerSec::lexical_block_0::szLogLen,
                  (FILE *)this->mpLogFile);
      if (LoggingPerSec::lexical_block_0::write_len < LoggingPerSec::lexical_block_0::szLogLen) {
        piVar3 = __errno_location();
        pcVar4 = strerror(*piVar3);
        pTVar1 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog
                  (pTVar1,8,"StatisticsCollector::LoggingPerSec(), fwrite1 failed = %s",pcVar4);
        fclose((FILE *)this->mpLogFile);
        this->mpLogFile = (FILE *)0x0;
      }
      else {
                    /* Unresolved local var: size_t i@[???] */
        for (local_24 = 0; local_24 < 3; local_24 = local_24 + 1) {
          StData::toString((StData *)(this->mStDataPerSec + local_24),
                           LoggingPerSec::lexical_block_0::data_str,0x1000);
          sprintf(LoggingPerSec::lexical_block_0::szLog,"                  [%s] %s\n",
                  this->mpStatisticsTags + local_24,LoggingPerSec::lexical_block_0::data_str);
          LoggingPerSec::lexical_block_0::szLogLen = strlen(LoggingPerSec::lexical_block_0::szLog);
          StData::reset((StData *)(this->mStDataPerSec + local_24));
          LoggingPerSec::lexical_block_0::write_len =
               fwrite(LoggingPerSec::lexical_block_0::szLog,1,
                      LoggingPerSec::lexical_block_0::szLogLen,(FILE *)this->mpLogFile);
          if (LoggingPerSec::lexical_block_0::write_len < LoggingPerSec::lexical_block_0::szLogLen)
          {
            piVar3 = __errno_location();
            pcVar4 = strerror(*piVar3);
            pTVar1 = nsl::G_TraceLog();
            nsl::TraceLog::sysLog
                      (pTVar1,8,"StatisticsCollector::LoggingPerSec(), fwrite1 failed = %s",pcVar4);
            fclose((FILE *)this->mpLogFile);
            this->mpLogFile = (FILE *)0x0;
            return;
          }
        }
        if (this->mpLogFile != (FILE *)0x0) {
          fclose((FILE *)this->mpLogFile);
        }
        this->mpLogFile = (FILE *)0x0;
        iVar2 = this->mLastLoggingDay;
        iVar11 = GetDay(this);
        if (iVar2 != iVar11) {
          pFVar5 = fopen(this->mpDayFileName,"a+");
          this->mpLogFile = (FILE *)pFVar5;
          if (this->mpLogFile == (FILE *)0x0) {
            pTVar1 = nsl::G_TraceLog();
            nsl::TraceLog::sysLog
                      (pTVar1,8,
                       "StatisticsCollector::LoggingPerSec(), mpDayFileName fopen failed = %s",
                       this->mpDayFileName);
          }
          else {
                    /* Unresolved local var: size_t i@[???] */
            for (local_20 = 0; local_20 < 3; local_20 = local_20 + 1) {
              StData::toString((StData *)(this->mStDataPerSec + local_20),
                               LoggingPerSec::lexical_block_0::data_str,0x1000);
              pacVar17 = this->mpStatisticsTags + local_20;
              iVar2 = GetDay(this);
              iVar11 = GetMonth(this);
              iVar12 = GetYear(this);
              sprintf(LoggingPerSec::lexical_block_0::szLog,"[%02d%02d%02d] [%s] %s\n",iVar12,iVar11
                      ,iVar2,pacVar17,LoggingPerSec::lexical_block_0::data_str);
              LoggingPerSec::lexical_block_0::szLogLen =
                   strlen(LoggingPerSec::lexical_block_0::szLog);
              StData::reset((StData *)(this->mStDataPerDay + local_20));
              LoggingPerSec::lexical_block_0::write_len =
                   fwrite(LoggingPerSec::lexical_block_0::szLog,1,
                          LoggingPerSec::lexical_block_0::szLogLen,(FILE *)this->mpLogFile);
              if (LoggingPerSec::lexical_block_0::write_len <
                  LoggingPerSec::lexical_block_0::szLogLen) {
                piVar3 = __errno_location();
                pcVar4 = strerror(*piVar3);
                pTVar1 = nsl::G_TraceLog();
                nsl::TraceLog::sysLog
                          (pTVar1,8,"StatisticsCollector::LoggingPerSec(), fwrite3 failed = %s",
                           pcVar4);
                fclose((FILE *)this->mpLogFile);
                this->mpLogFile = (FILE *)0x0;
                return;
              }
            }
            if (this->mpLogFile != (FILE *)0x0) {
              fclose((FILE *)this->mpLogFile);
            }
            this->mpLogFile = (FILE *)0x0;
            iVar2 = GetDay(this);
            this->mLastLoggingDay = iVar2;
            DataInitialization(this,true);
          }
        }
      }
    }
  }
  return;
}

// Address: 0x80919aa
// Name: StatisticsCollector::SetLogFileName
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/StatisticsCollector.cpp:275
// Evidence: ev_e89a7d6e720de127929385163ee65533c2e696d72858594fe4cf0c5883aa159f
/* DWARF original prototype: bool SetLogFileName(StatisticsCollector * this, char * logDir, int
   serviceId) */

bool __thiscall
StatisticsCollector::SetLogFileName(StatisticsCollector *this,char *logDir,int serviceId)

{
  bool bVar1;
  
  this->mServiceId = serviceId;
  sprintf(this->mpDayFileName,"%s/%s/DaySt_%d.log",logDir,this->mpStLogDir,serviceId);
  sprintf(this->mpSecFileName,"%s/%s/SecSt_%d.log",logDir,this->mpStLogDir,serviceId);
  bVar1 = makeLogDir(this);
  return bVar1;
}

// Address: 0x8091a32
// Name: StatisticsCollector::DataInitialization
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/StatisticsCollector.cpp:283
// Evidence: ev_d1e556b8761b203d6ee719e6d585528f932fe886730da7ef805ecf9a41cd0df6
/* DWARF original prototype: void DataInitialization(StatisticsCollector * this, bool dayDateInit)
    */

void __thiscall StatisticsCollector::DataInitialization(StatisticsCollector *this,bool dayDateInit)

{
  uint local_14;
  uint local_10;
  
  if (dayDateInit) {
                    /* Unresolved local var: size_t i@[???] */
    for (local_14 = 0; local_14 < 3; local_14 = local_14 + 1) {
      StData::reset((StData *)(this->mStDataPerDay + local_14));
    }
  }
  else {
                    /* Unresolved local var: size_t i@[???] */
    for (local_10 = 0; local_10 < 3; local_10 = local_10 + 1) {
      StData::reset((StData *)(this->mStDataPerSec + local_10));
    }
  }
  return;
}

// Address: 0x8091aaa
// Name: StatisticsCollector::makeLogDir
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/StatisticsCollector.cpp:303
// Evidence: ev_1c506eb8713300c3293883e437652f3fa93b10e8a0e63bf2e02051c7ae787116
/* DWARF original prototype: bool makeLogDir(StatisticsCollector * this) */

bool __thiscall StatisticsCollector::makeLogDir(StatisticsCollector *this)

{
  Script *pSVar1;
  char *pcVar2;
  int iVar3;
  int *piVar4;
  TraceLog *pTVar5;
  char local_464 [1024];
  stat local_64;
  
                    /* Unresolved local var: stat st@[???]
                       Unresolved local var: char[1024] logdname@[???] */
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,0,1);
  sprintf(local_464,"%s/%s",pcVar2,this->mpStLogDir);
  iVar3 = stat(local_464,&local_64);
  if (iVar3 < 0) {
    piVar4 = __errno_location();
    if (*piVar4 != 2) {
      piVar4 = __errno_location();
      iVar3 = *piVar4;
      piVar4 = __errno_location();
      pcVar2 = strerror(*piVar4);
      pTVar5 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar5,7,"StatisticsCollector::makeLogDir() stat() errmsg[%s(%d)] %s",pcVar2,iVar3,
                 local_464);
      return false;
    }
    pTVar5 = nsl::G_TraceLog();
    iVar3 = nsl::TraceLog::MakeDir(pTVar5,local_464);
    if (iVar3 < 0) {
      piVar4 = __errno_location();
      iVar3 = *piVar4;
      piVar4 = __errno_location();
      pcVar2 = strerror(*piVar4);
      pTVar5 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar5,7,"StatisticsCollector::makeLogDir() mkdir() errmsg[%s(%d)] %s",pcVar2,iVar3
                 ,local_464);
      return false;
    }
  }
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,0,1);
  sprintf(local_464,"%s/%s",pcVar2,this->mpStOldLogDir);
  iVar3 = stat(local_464,&local_64);
  if (iVar3 < 0) {
    piVar4 = __errno_location();
    if (*piVar4 != 2) {
      piVar4 = __errno_location();
      iVar3 = *piVar4;
      piVar4 = __errno_location();
      pcVar2 = strerror(*piVar4);
      pTVar5 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar5,7,"StatisticsCollector::makeLogDir() stat() errmsg[%s(%d)] %s",pcVar2,iVar3,
                 local_464);
      return false;
    }
    pTVar5 = nsl::G_TraceLog();
    iVar3 = nsl::TraceLog::MakeDir(pTVar5,local_464);
    if (iVar3 < 0) {
      piVar4 = __errno_location();
      iVar3 = *piVar4;
      piVar4 = __errno_location();
      pcVar2 = strerror(*piVar4);
      pTVar5 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar5,7,"StatisticsCollector::makeLogDir() mkdir() errmsg[%s(%d)] %s",pcVar2,iVar3
                 ,local_464);
      return false;
    }
  }
  return true;
}

// Address: 0x8091d1e
// Name: StatisticsCollector::backupLogFile
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/StatisticsCollector.cpp:351
// Evidence: ev_e552cad3cf2d57dc7c69ced41b81d4ac8d8c6f6fa69a05518ed2c5080240cfc8
/* DWARF original prototype: bool backupLogFile(StatisticsCollector * this, bool isDayLog) */

bool __thiscall StatisticsCollector::backupLogFile(StatisticsCollector *this,bool isDayLog)

{
  bool bVar1;
  int iVar2;
  int iVar3;
  int iVar4;
  Script *pSVar5;
  char *pcVar6;
  int iVar7;
  int *piVar8;
  TraceLog *pTVar9;
  int iVar10;
  int iVar11;
  char local_41c [1036];
  
                    /* Unresolved local var: char[1024] renfname@[???] */
  bVar1 = makeLogDir(this);
  if (bVar1) {
    if (isDayLog) {
      iVar2 = GetDay(this);
      iVar3 = GetMonth(this);
      iVar4 = GetYear(this);
      iVar7 = this->mServiceId;
      pSVar5 = nsl::G_Script();
      pcVar6 = nsl::Script::findCharValue(pSVar5,0,1);
      sprintf(local_41c,"%s/%s/DaySt_%d#%02d%02d%02d.log",pcVar6,this->mpStOldLogDir,iVar7,iVar4,
              iVar3,iVar2);
      iVar7 = rename(this->mpDayFileName,local_41c);
      if (iVar7 < 0) {
        piVar8 = __errno_location();
        iVar7 = *piVar8;
        piVar8 = __errno_location();
        pcVar6 = strerror(*piVar8);
        pTVar9 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog
                  (pTVar9,7,"backupLogFile rename() errmsg[%s(%d)] %s",pcVar6,iVar7,local_41c);
      }
    }
    else {
      iVar2 = GetMin(this);
      iVar3 = GetHour(this);
      iVar4 = GetDay(this);
      iVar10 = GetMonth(this);
      iVar11 = GetYear(this);
      iVar7 = this->mServiceId;
      pSVar5 = nsl::G_Script();
      pcVar6 = nsl::Script::findCharValue(pSVar5,0,1);
      sprintf(local_41c,"%s/%s/SecSt_%d#%02d%02d%02d-%02d%02d.log",pcVar6,this->mpStOldLogDir,iVar7,
              iVar11,iVar10,iVar4,iVar3,iVar2);
      iVar7 = rename(this->mpSecFileName,local_41c);
      if (iVar7 < 0) {
        piVar8 = __errno_location();
        iVar7 = *piVar8;
        piVar8 = __errno_location();
        pcVar6 = strerror(*piVar8);
        pTVar9 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog
                  (pTVar9,7,"backupLogFile2 rename() errmsg[%s(%d)] %s",pcVar6,iVar7,local_41c);
      }
    }
  }
  return false;
}

// Address: 0x8091fb6
// Name: StatisticsCollector::StatisticsCollector
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/StatisticsCollector.cpp:388
// Evidence: ev_166bbd3ec53a90577b32c2d6f13799112e7278ea1ff03e36e16de41f94f54c9d
/* DWARF original prototype: void StatisticsCollector(StatisticsCollector * this) */

void __thiscall StatisticsCollector::StatisticsCollector(StatisticsCollector *this)

{
  size_t sVar1;
  int iVar2;
  uint local_10;
  
  this->_vptr_StatisticsCollector = (_func_int_varargs **)&PTR__StatisticsCollector_0815d258;
  this->mpLogFile = (FILE *)0x0;
  this->mpDayFileName[0] = '\0';
  this->mpSecFileName[0] = '\0';
  strncpy(this->mpStLogDir,"statistics",0x400);
  strncpy(this->mpStOldLogDir,"statistics/old_statistics",0x400);
                    /* Unresolved local var: size_t i@[???] */
  for (local_10 = 0; local_10 < 3; local_10 = local_10 + 1) {
    if (local_10 == 1) {
      strncpy(this->mpStatisticsTags[1],"REGIST_CANCEL",0x200);
    }
    else if (local_10 == 0) {
      strncpy(this->mpStatisticsTags[0],"REGIST_ITEM  ",0x200);
    }
    else if (local_10 == 2) {
      strncpy(this->mpStatisticsTags[2],"BIDDING      ",0x200);
    }
  }
  strncpy(this->LINE_STR,
          "----------------------------------------------------------------------------\n",0x200);
  sVar1 = strlen(this->LINE_STR);
  this->LINE_LEN = sVar1;
  DataInitialization(this,true);
  DataInitialization(this,false);
  SetTimeToNow(this);
  iVar2 = GetDay(this);
  this->mLastLoggingDay = iVar2;
  return;
}

// Address: 0x8092158
// Name: StatisticsCollector::~StatisticsCollector
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/StatisticsCollector.cpp:430
// Evidence: ev_cabb4d34d57f59fdfc01825ea398638b3eb99df22ea11216003e14a88d7503e2
/* WARNING: Removing unreachable block (ram,0x0809218e) */
/* DWARF original prototype: void ~StatisticsCollector(StatisticsCollector * this, int __in_chrg) */

void __thiscall StatisticsCollector::~StatisticsCollector(StatisticsCollector *this,int __in_chrg)

{
  this->_vptr_StatisticsCollector = (_func_int_varargs **)&PTR__StatisticsCollector_0815d258;
  if (this->mpLogFile != (FILE *)0x0) {
    fclose((FILE *)this->mpLogFile);
  }
  return;
}

// Address: 0x809219c
// Name: StatisticsCollector::~StatisticsCollector
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/StatisticsCollector.cpp:430
// Evidence: ev_d0c6304da448d9d3fe43775243dcde254c1cf92a825a67fc2e255b6b7a16c1f4
/* DWARF original prototype: void ~StatisticsCollector(StatisticsCollector * this, int __in_chrg) */

void __thiscall StatisticsCollector::~StatisticsCollector(StatisticsCollector *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~StatisticsCollector(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x80921ba
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/StatisticsCollector.cpp:436
// Evidence: ev_4cdeeb2297ebc4c58955f665de2b19ff462d17ef7115012a967c7a7c5d2c0b5f
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
    if (nsl::GlobalInstance<nsl::TraceLog>::sync == '\0') {
      nsl::GlobalInstance<nsl::TraceLog>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock
                (&nsl::GlobalInstance<nsl::TraceLog>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::TraceLog>::sync,&__dso_handle);
    }
    if (nsl::GlobalInstance<StatisticsCollector>::sync == '\0') {
      nsl::GlobalInstance<StatisticsCollector>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock
                (&nsl::GlobalInstance<StatisticsCollector>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<StatisticsCollector>::sync,&__dso_handle);
    }
    if (nsl::GlobalInstance<nsl::Script>::sync == '\0') {
      nsl::GlobalInstance<nsl::Script>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<nsl::Script>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::Script>::sync,&__dso_handle);
    }
  }
  return;
}

// Address: 0x80922b9
// Name: _GLOBAL__I__ZN19StatisticsCollector28MAX_STATISTICS_LOG_FILE_SIZEE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/StatisticsCollector.cpp:436
// Evidence: ev_d2b804cbb4341029d41f4a284465a4fe229faa45d54bdd4425349bb4d6e4d20a
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN19StatisticsCollector28MAX_STATISTICS_LOG_FILE_SIZEE(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

