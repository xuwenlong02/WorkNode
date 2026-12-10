/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80b5928
// Name: nsl::TraceLog::init
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:35
// Evidence: ev_15bafc579674f8d34b0ef2af7ed7afbfb6207f98c4d7e451ac780162a8c93c35
/* DWARF original prototype: int init(TraceLog * this, char * ServiceName, char * ServiceIdentity)
    */

int __thiscall nsl::TraceLog::init(TraceLog *this,char *ServiceName,char *ServiceIdentity)

{
  int iVar1;
  int iVar2;
  int iVar3;
  int iVar4;
  int iVar5;
  Script *pSVar6;
  char *pcVar7;
  char *pcVar8;
  int iVar9;
  char local_47c [1024];
  stat local_7c;
  time_t local_24;
  tm *local_20;
  
  this->mpServiceIdentity = ServiceIdentity;
  memset(this->logfname,0,0x100);
  memset(this->errfname,0,0x100);
  memset(this->statfname,0,0x100);
  pSVar6 = G_Script();
  pcVar7 = Script::findCharValue(pSVar6,0,1);
  sprintf(this->logfname,"%s/Info_%s.log",pcVar7,ServiceIdentity);
  pSVar6 = G_Script();
  pcVar7 = Script::findCharValue(pSVar6,0,1);
  sprintf(this->errfname,"%s/Error_%s.log",pcVar7,ServiceIdentity);
  pSVar6 = G_Script();
  pcVar8 = Script::findCharValue(pSVar6,0,1);
  pcVar7 = ServiceIdentity;
  sprintf(this->statfname,"%s/Stat_%s.log",pcVar8,ServiceIdentity);
  iVar9 = access(this->logfname,0);
  if (iVar9 == 0) {
                    /* Unresolved local var: char[1024] backup_name@[???]
                       Unresolved local var: stat st@[???]
                       Unresolved local var: time_t log_now@[???]
                       Unresolved local var: tm * tm_now@[???] */
    pSVar6 = G_Script();
    pcVar8 = Script::findCharValue(pSVar6,0,1);
    sprintf(local_47c,"%s/old_log",pcVar8,pcVar7);
    iVar9 = stat(local_47c,&local_7c);
    if ((iVar9 < 0) && (iVar9 = MakeDir(this,local_47c), iVar9 < 0)) {
      return -1;
    }
    local_24 = time((time_t *)0x0);
    local_20 = localtime(&local_24);
    iVar9 = local_20->tm_sec;
    iVar1 = local_20->tm_min;
    iVar2 = local_20->tm_hour;
    iVar3 = local_20->tm_mday;
    iVar4 = local_20->tm_mon;
    iVar5 = local_20->tm_year;
    pSVar6 = G_Script();
    pcVar7 = Script::findCharValue(pSVar6,0,1);
    sprintf(local_47c,"%s/old_log/Info_%s#%02d%02d%02d_%02d%02d%02d.log",pcVar7,ServiceIdentity,
            iVar5 % 100,iVar4 + 1,iVar3,iVar2,iVar1,iVar9);
    rename(this->logfname,local_47c);
    iVar9 = local_20->tm_sec;
    iVar1 = local_20->tm_min;
    iVar2 = local_20->tm_hour;
    iVar3 = local_20->tm_mday;
    iVar4 = local_20->tm_mon;
    iVar5 = local_20->tm_year;
    pSVar6 = G_Script();
    pcVar7 = Script::findCharValue(pSVar6,0,1);
    sprintf(local_47c,"%s/old_log/Error_%s#%02d%02d%02d_%02d%02d%02d.log",pcVar7,ServiceIdentity,
            iVar5 % 100,iVar4 + 1,iVar3,iVar2,iVar1,iVar9);
    rename(this->errfname,local_47c);
    iVar9 = local_20->tm_sec;
    iVar1 = local_20->tm_min;
    iVar2 = local_20->tm_hour;
    iVar3 = local_20->tm_mday;
    iVar4 = local_20->tm_mon;
    iVar5 = local_20->tm_year;
    pSVar6 = G_Script();
    pcVar7 = Script::findCharValue(pSVar6,0,1);
    sprintf(local_47c,"%s/old_log/Stat_%s#%02d%02d%02d_%02d%02d%02d.log",pcVar7,ServiceIdentity,
            iVar5 % 100,iVar4 + 1,iVar3,iVar2,iVar1,iVar9);
    rename(this->statfname,local_47c);
  }
  setMask(this);
  iVar9 = set_fd(this,99);
  if (iVar9 < 0) {
    iVar9 = -1;
  }
  else {
    iVar9 = 0;
  }
  return iVar9;
}

// Address: 0x80b5dd8
// Name: nsl::TraceLog::setMask
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:113
// Evidence: ev_e3d52965c9dc0cee60d942d8fbdc5adf47f2f11704f5c0108a98e52356949ff7
/* DWARF original prototype: void setMask(TraceLog * this) */

void __thiscall nsl::TraceLog::setMask(TraceLog *this)

{
  Script *pSVar1;
  char *pcVar2;
  
  pSVar1 = G_Script();
  pcVar2 = Script::findCharValue(pSVar1,0,0xe);
  set_mask(this,0,pcVar2);
  pSVar1 = G_Script();
  pcVar2 = Script::findCharValue(pSVar1,0,0xf);
  set_mask(this,1,pcVar2);
  pSVar1 = G_Script();
  pcVar2 = Script::findCharValue(pSVar1,0,0x10);
  set_mask(this,2,pcVar2);
  pSVar1 = G_Script();
  pcVar2 = Script::findCharValue(pSVar1,0,0x11);
  set_mask(this,3,pcVar2);
  pSVar1 = G_Script();
  pcVar2 = Script::findCharValue(pSVar1,0,0x12);
  set_mask(this,4,pcVar2);
  pSVar1 = G_Script();
  pcVar2 = Script::findCharValue(pSVar1,0,0x13);
  set_mask(this,5,pcVar2);
  pSVar1 = G_Script();
  pcVar2 = Script::findCharValue(pSVar1,0,0x14);
  set_mask(this,6,pcVar2);
  pSVar1 = G_Script();
  pcVar2 = Script::findCharValue(pSVar1,0,0x15);
  set_mask(this,7,pcVar2);
  pSVar1 = G_Script();
  pcVar2 = Script::findCharValue(pSVar1,0,0x16);
  set_mask(this,8,pcVar2);
  return;
}

// Address: 0x80b5fb4
// Name: nsl::TraceLog::checkLogServer
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:138
// Evidence: ev_9e8813d67e08542e4fc6fd2544b4591339dc8537f33aa1d51350bf646845b715
/* DWARF original prototype: bool checkLogServer(TraceLog * this) */

bool __thiscall nsl::TraceLog::checkLogServer(TraceLog *this)

{
  this->write_to_logserver = false;
  return this->write_to_logserver;
}

// Address: 0x80b5fce
// Name: nsl::TraceLog::setLogSendThread
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:155
// Evidence: ev_2c9f6a63b7bca356732302256bfe60c9547b4884da7be865ba548a7d2d64d702
/* DWARF original prototype: void setLogSendThread(TraceLog * this, LogSendThread * pLogSendThread)
    */

void __thiscall nsl::TraceLog::setLogSendThread(TraceLog *this,LogSendThread *pLogSendThread)

{
  this->logSendThread_ = pLogSendThread;
  return;
}

// Address: 0x80b5fe0
// Name: nsl::TraceLog::getBaseName
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:160
// Evidence: ev_eb2eff0d23fe31e4a20799e4af67417bacfcb1b7490afd7f0f99a87b32fbe9cd
/* DWARF original prototype: char * getBaseName(TraceLog * this, char * pName) */

char * __thiscall nsl::TraceLog::getBaseName(TraceLog *this,char *pName)

{
  char *pcVar1;
  
  pcVar1 = basename(pName);
  return pcVar1;
}

// Address: 0x80b5ff4
// Name: nsl::TraceLog::MakeDir
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:178
// Evidence: ev_ac36046f67f080b94ad4fab63a7dabd52163963c7d81d08b32f7ccc9d28c44f5
/* DWARF original prototype: int MakeDir(TraceLog * this, char * DirName) */

int __thiscall nsl::TraceLog::MakeDir(TraceLog *this,char *DirName)

{
  int iVar1;
  
  iVar1 = mkdir(DirName,0x1c0);
  return iVar1;
}

// Address: 0x80b6010
// Name: nsl::TraceLog::VsnPrintf
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:191
// Evidence: ev_d2bcb634e0e0cf73d391bb8a821038756ecc9c251fc9a97b8ec1f38824217d4a
/* DWARF original prototype: int VsnPrintf(TraceLog * this, char * tmpbuf, int nSize, char * msg,
   va_list ap) */

int __thiscall nsl::TraceLog::VsnPrintf(TraceLog *this,char *tmpbuf,int nSize,char *msg,va_list ap)

{
  int iVar1;
  
  iVar1 = vsnprintf(tmpbuf,nSize,msg,ap);
  return iVar1;
}

// Address: 0x80b6038
// Name: nsl::TraceLog::SnPrintf
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:204
// Evidence: ev_0139e9264fede2b35bd5f23ba04cc193a2c5d6bd57a2a85ef5cbf64827ac2641
/* DWARF original prototype: int SnPrintf(TraceLog * this, char * buf, int nSize, char * des, char *
   Data, char * Time, char * tmpbuf) */

int __thiscall
nsl::TraceLog::SnPrintf
          (TraceLog *this,char *buf,int nSize,char *des,char *Data,char *Time,char *tmpbuf)

{
  int iVar1;
  
  iVar1 = snprintf(buf,0x2028,des,this->cur_date,this->cur_time,tmpbuf);
  return iVar1;
}

// Address: 0x80b6076
// Name: nsl::TraceLog::sysNSL_LOG_date_ch
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:219
// Evidence: ev_63142fcba87fc9181c1113c363a4dcc424c67b45fafb9485b8d08ace68662716
/* DWARF original prototype: void sysNSL_LOG_date_ch(TraceLog * this) */

void __thiscall nsl::TraceLog::sysNSL_LOG_date_ch(TraceLog *this)

{
  int *piVar1;
  char *pcVar2;
  int iVar3;
  char *pcVar4;
  Script *this_00;
  char local_2094 [4096];
  char local_1094 [4096];
  stat local_94;
  time_t local_3c;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> local_38;
  char *local_34;
  int local_2c;
  int local_28;
  tm *local_24;
  int local_20;
  
                    /* Unresolved local var: char[4096] logdname@[???]
                       Unresolved local var: char[4096] renfname@[???]
                       Unresolved local var: char * orifname@[???]
                       Unresolved local var: stat st@[???]
                       Unresolved local var: int size@[???]
                       Unresolved local var: int rst@[???]
                       Unresolved local var: int i@[???]
                       Unresolved local var: TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>
                       slock@[???]
                       Unresolved local var: time_t now@[???]
                       Unresolved local var: tm * tm_now@[???]
                       Unresolved local var: int ret@[???] */
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::TScopedLock(&local_38,&this->lockLog);
  local_2c = stat(this->logfname,&local_94);
  if (local_2c < 0) {
    piVar1 = __errno_location();
    iVar3 = *piVar1;
    piVar1 = __errno_location();
    pcVar2 = strerror(*piVar1);
                    /* try { // try from 080b60f4 to 080b662f has its CatchHandler @ 080b6632 */
    errorLog(this,"sysNSL_LOG_date_ch stat() errmsg[%s(%d)] [%s]",pcVar2,iVar3,this->logfname);
                    /* WARNING: Subroutine does not return */
    exit(1);
  }
  pcVar2 = (char *)0x0;
  iVar3 = access(this->logfname,0);
  if (iVar3 == 0) {
    if (0x1388000 < local_94.st_size) {
      bChangedDataForLog = true;
    }
    if (bChangedDataForLog == true) {
      bChangedDataForLog = false;
      this_00 = G_Script();
      pcVar2 = Script::findCharValue(this_00,0,1);
      sprintf(local_1094,"%s/old_log",pcVar2);
      local_2c = stat(local_1094,&local_94);
      if (local_2c < 0) {
        piVar1 = __errno_location();
        if (*piVar1 != 2) {
          piVar1 = __errno_location();
          iVar3 = *piVar1;
          piVar1 = __errno_location();
          pcVar4 = strerror(*piVar1);
          pcVar2 = "sysNSL_LOG_date_ch stat() errmsg[%s(%d)]";
          errorLog(this,"sysNSL_LOG_date_ch stat() errmsg[%s(%d)]",pcVar4,iVar3);
          goto LAB_080b664d;
        }
        iVar3 = MakeDir(this,local_1094);
        if (iVar3 < 0) {
          piVar1 = __errno_location();
          iVar3 = *piVar1;
          piVar1 = __errno_location();
          pcVar4 = strerror(*piVar1);
          pcVar2 = "sysNSL_LOG_date_ch mkdir() errmsg[%s(%d)]";
          errorLog(this,"sysNSL_LOG_date_ch mkdir() errmsg[%s(%d)]",pcVar4,iVar3);
          goto LAB_080b664d;
        }
      }
      local_20 = close(this->logfd);
      if (local_20 != 0) {
        iVar3 = this->logfd;
        piVar1 = __errno_location();
        pcVar2 = strerror(*piVar1);
        printf("file close error (\'%s\'), fd=%d\n",pcVar2,iVar3);
      }
      local_20 = close(this->errfd);
      if (local_20 != 0) {
        iVar3 = this->errfd;
        piVar1 = __errno_location();
        pcVar2 = strerror(*piVar1);
        printf("file close error (\'%s\'), fd=%d\n",pcVar2,iVar3);
      }
      local_20 = close(this->statfd);
      if (local_20 != 0) {
        iVar3 = this->statfd;
        piVar1 = __errno_location();
        pcVar2 = strerror(*piVar1);
        printf("file close error (\'%s\'), fd=%d\n",pcVar2,iVar3);
      }
      for (local_28 = 0; local_28 < 3; local_28 = local_28 + 1) {
        if (local_28 == 0) {
          local_3c = time((time_t *)0x0);
          local_24 = localtime(&local_3c);
        }
        if (local_28 == 0) {
          local_34 = this->logfname;
          sprintf(local_2094,"%s/Info_%sB#%02d%02d%02d_%02d%02d%02d.log",local_1094,
                  this->mpServiceIdentity,local_24->tm_year % 100,local_24->tm_mon + 1,
                  local_24->tm_mday,local_24->tm_hour,local_24->tm_min,local_24->tm_sec);
        }
        else if (local_28 == 1) {
          local_34 = this->errfname;
          sprintf(local_2094,"%s/Error_%sB#%02d%02d%02d_%02d%02d%02d.log",local_1094,
                  this->mpServiceIdentity,local_24->tm_year % 100,local_24->tm_mon + 1,
                  local_24->tm_mday,local_24->tm_hour,local_24->tm_min,local_24->tm_sec);
        }
        else {
          local_34 = this->statfname;
          sprintf(local_2094,"%s/Stat_%sB#%02d%02d%02d_%02d%02d%02d.log",local_1094,
                  this->mpServiceIdentity,local_24->tm_year % 100,local_24->tm_mon + 1,
                  local_24->tm_mday,local_24->tm_hour,local_24->tm_min,local_24->tm_sec);
        }
        iVar3 = rename(local_34,local_2094);
        if (iVar3 < 0) {
          set_fd(this,0x148);
          piVar1 = __errno_location();
          iVar3 = *piVar1;
          piVar1 = __errno_location();
          pcVar2 = strerror(*piVar1);
          errorLog(this,"sysNSL_LOG_date_ch rename() errmsg[%s(%d)]",pcVar2,iVar3);
        }
      }
      pcVar2 = (char *)0x14e;
      set_fd(this,0x14e);
    }
  }
  else if (this->bNeedToLeaveErrorLogForOverSize != false) {
    piVar1 = __errno_location();
    iVar3 = *piVar1;
    piVar1 = __errno_location();
    pcVar4 = strerror(*piVar1);
    pcVar2 = "sysNSL_LOG_date_ch access fail : errmsg[%s(%d)] : logfilename[%s]";
    errorLog(this,"sysNSL_LOG_date_ch access fail : errmsg[%s(%d)] : logfilename[%s]",pcVar4,iVar3,
             this->logfname);
    this->bNeedToLeaveErrorLogForOverSize = false;
  }
LAB_080b664d:
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::~TScopedLock(&local_38,(int)pcVar2);
  return;
}

// Address: 0x80b6664
// Name: nsl::TraceLog::sysLog
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:340
// Evidence: ev_9423d331a7ab12b7d67653995537aa928ff37c81df5191ff66567e6674009360
/* DWARF original prototype: void sysLog(TraceLog * this, int flag, char * msg, ...) */

void __thiscall nsl::TraceLog::sysLog(TraceLog *this,int flag,char *msg,...)

{
  int iVar1;
  char local_1040 [2087];
  char acStack_819 [2049];
  va_list local_18;
  char local_11;
  size_t local_10;
  
                    /* Unresolved local var: bool other_file_log@[???]
                       Unresolved local var: int len@[???]
                       Unresolved local var: va_list ap@[???]
                       Unresolved local var: char[2048] tmpbuf@[???]
                       Unresolved local var: char[2088] buf@[???] */
  local_11 = '\0';
  if (flag == 9) {
    local_11 = '\x01';
  }
  else {
    iVar1 = get_mask(this,flag);
    if (iVar1 == 0) {
      return;
    }
  }
  local_18 = &stack0x00000010;
  local_10 = VsnPrintf(this,acStack_819 + 1,0x800,msg,local_18);
  get_time(this,this->cur_date,this->cur_time);
  for (; acStack_819[local_10] == '\n'; local_10 = local_10 + -1) {
    acStack_819[local_10] = '\0';
  }
  local_10 = SnPrintf(this,local_1040,0x2028,"%s %s : %s\n",this->cur_date,this->cur_time,
                      acStack_819 + 1);
  if (-1 < (int)local_10) {
    if (this->write_to_logserver == false) {
      sysNSL_LOG_date_ch(this);
      if (this->logfd < 1) {
        puts("syslog fd error");
      }
      else if (local_11 == '\0') {
        if (flag == 7) {
          write(this->errfd,local_1040,local_10);
        }
        write(this->logfd,local_1040,local_10);
      }
      else {
        write(this->statfd,local_1040,local_10);
      }
    }
    else {
      LogSendThread::SendLogMsg(this->logSendThread_,local_1040,local_10);
    }
  }
  return;
}

// Address: 0x80b6842
// Name: nsl::TraceLog::errorLog
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:416
// Evidence: ev_cf83d93adee494ea0ed90ad19f21831bf06904d3bccc2fd295419ff4b26acdd5
/* DWARF original prototype: void errorLog(TraceLog * this, char * msg, ...) */

void __thiscall nsl::TraceLog::errorLog(TraceLog *this,char *msg,...)

{
  char local_103c [2087];
  char acStack_815 [2049];
  va_list local_14;
  size_t local_10;
  
                    /* Unresolved local var: int len@[???]
                       Unresolved local var: va_list ap@[???]
                       Unresolved local var: char[2048] tmpbuf@[???]
                       Unresolved local var: char[2088] buf@[???] */
  local_14 = &stack0x0000000c;
  local_10 = VsnPrintf(this,acStack_815 + 1,0x800,msg,local_14);
  get_time(this,this->cur_date,this->cur_time);
  for (; acStack_815[local_10] == '\n'; local_10 = local_10 + -1) {
    acStack_815[local_10] = '\0';
  }
  local_10 = SnPrintf(this,local_103c,0x2028,"%s %s : %s\n",this->cur_date,this->cur_time,
                      acStack_815 + 1);
  write(this->errfd,local_103c,local_10);
  return;
}

// Address: 0x80b6934
// Name: nsl::TraceLog::get_mask
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:440
// Evidence: ev_4b10cc273bc33e39813b8cfbcb756b76bdae55ec08f34dfb4373b7e7589bbbda
/* DWARF original prototype: int get_mask(TraceLog * this, int bit) */

int __thiscall nsl::TraceLog::get_mask(TraceLog *this,int bit)

{
  return (uint)(0 < (1 << ((byte)bit & 0x1f) & this->logmask));
}

// Address: 0x80b6968
// Name: nsl::TraceLog::set_mask
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:449
// Evidence: ev_1a0bec13a1c4985b25d76f97164da838f59b7ade803e8de90661167786416aba
/* DWARF original prototype: void set_mask(TraceLog * this, int bit, char * yesno) */

void __thiscall nsl::TraceLog::set_mask(TraceLog *this,int bit,char *yesno)

{
  int iVar1;
  
  if (yesno != (char *)0x0) {
    iVar1 = strcmp(yesno,"yes");
    if (iVar1 == 0) {
      this->logmask = this->logmask | 1 << ((byte)bit & 0x1f);
    }
    else {
      iVar1 = strcmp(yesno,"no");
      if (iVar1 == 0) {
        this->logmask = this->logmask & ~(1 << ((byte)bit & 0x1f));
      }
    }
  }
  return;
}

// Address: 0x80b69fa
// Name: nsl::TraceLog::set_fd
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:462
// Evidence: ev_b8fdf58be8758c9eae84740648f1bb9e0e80a4e0a7a10be81ee5744c253a9520
/* DWARF original prototype: int set_fd(TraceLog * this, int line) */

int __thiscall nsl::TraceLog::set_fd(TraceLog *this,int line)

{
  FILE *pFVar1;
  int *piVar2;
  char *pcVar3;
  int iVar4;
  
                    /* Unresolved local var: FILE * fptr@[???] */
  pFVar1 = fopen(this->logfname,"w+");
  if (pFVar1 == (FILE *)0x0) {
    piVar2 = __errno_location();
    pcVar3 = strerror(*piVar2);
    fprintf(stderr,"CAN\'T OPEN OR CREATE THE FILE %s-%s\n",this->logfname,pcVar3);
    iVar4 = -1;
  }
  else {
    iVar4 = fileno(pFVar1);
    this->logfd = iVar4;
    pFVar1 = fopen(this->errfname,"w+");
    if (pFVar1 == (FILE *)0x0) {
      piVar2 = __errno_location();
      pcVar3 = strerror(*piVar2);
      fprintf(stderr,"CAN\'T OPEN OR CREATE THE FILE %s-%s\n",this->errfname,pcVar3);
      iVar4 = -1;
    }
    else {
      iVar4 = fileno(pFVar1);
      this->errfd = iVar4;
      pFVar1 = fopen(this->statfname,"w+");
      if (pFVar1 == (FILE *)0x0) {
        piVar2 = __errno_location();
        pcVar3 = strerror(*piVar2);
        fprintf(stderr,"CAN\'T OPEN OR CREATE THE FILE %s-%s\n",this->statfname,pcVar3);
        iVar4 = -1;
      }
      else {
        iVar4 = fileno(pFVar1);
        this->statfd = iVar4;
        iVar4 = 1;
      }
    }
  }
  return iVar4;
}

// Address: 0x80b6b6e
// Name: nsl::TraceLog::get_time
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:490
// Evidence: ev_51a1e0db2b5a07e0fc1a9d492f2f4845e84eea9652beddab8765461250156589
/* DWARF original prototype: void get_time(TraceLog * this, char * todaystr, char * timestr) */

void __thiscall nsl::TraceLog::get_time(TraceLog *this,char *todaystr,char *timestr)

{
  time_t local_14;
  tm *local_10;
  
                    /* Unresolved local var: time_t tval@[???]
                       Unresolved local var: tm * t@[???] */
  time(&local_14);
  local_10 = localtime(&local_14);
  if (todaystr != (char *)0x0) {
    sprintf(todaystr,"%04d%02d%02d",local_10->tm_year + 0x76c,local_10->tm_mon + 1,local_10->tm_mday
           );
  }
  if (timestr != (char *)0x0) {
    sprintf(timestr,"%02d%02d%02d",local_10->tm_hour,local_10->tm_min,local_10->tm_sec);
  }
  return;
}

// Address: 0x80b6c06
// Name: nsl::TraceLog::getServiceIdentity
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:540
// Evidence: ev_071ffd724cdfed3126c7e759cdc457611ed7815daa13e24afe6509a769c94f7a
/* DWARF original prototype: char * getServiceIdentity(TraceLog * this) */

char * __thiscall nsl::TraceLog::getServiceIdentity(TraceLog *this)

{
  return this->mpServiceIdentity;
}

// Address: 0x80b6c11
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:544
// Evidence: ev_fd846538ddc586c85e3cd263323c1a6e1554408a8b7ee8931c2685455ba077ae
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
    if (nsl::GlobalInstance<nsl::Script>::sync == '\0') {
      nsl::GlobalInstance<nsl::Script>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<nsl::Script>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::Script>::sync,&__dso_handle);
    }
  }
  return;
}

// Address: 0x80b6cd3
// Name: _GLOBAL__I__ZN3nsl8TraceLog4initEPcS1_
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TraceLog.cpp:544
// Evidence: ev_2f0ca8332ef4621ab4b142374e88cc1e141219922422f6cba71b205af87cdfcd
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl8TraceLog4initEPcS1_(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

