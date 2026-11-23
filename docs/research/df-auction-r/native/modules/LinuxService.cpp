/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80a39b4
// Name: nsl::Neof_registerSignalHandler
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:18
// Evidence: ev_3e0b9d2ea8a71b6be2e323044c661e9405787fc3c92d17b03737b2b37c48ed68
bool nsl::Neof_registerSignalHandler(int sig,undefined1 *func_name)

{
  int iVar1;
  sigaction local_124;
  _union_1051 local_98;
  sigset_t sStack_94;
  undefined4 local_14;
  
                    /* Unresolved local var: sigaction act@[???]
                       Unresolved local var: sigaction oact@[???] */
  local_98.sa_handler = (__sighandler_t)func_name;
  sigemptyset(&sStack_94);
  if (sig == 0xe) {
    local_14 = 0x20000000;
  }
  else {
    local_14 = 0x10000000;
  }
  iVar1 = sigaction(sig,(sigaction *)&local_98,&local_124);
  if (-1 >= iVar1) {
    printf(&DAT_0815f263,sig);
  }
  return -1 < iVar1;
}

// Address: 0x80a3a43
// Name: nsl::Neof_SignalHandler
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:45
// Evidence: ev_ca5c9c5f3df2857599b58ebebf8cab37bb48d6d4b23d9e069b37cc95c84ea91f
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */

void nsl::Neof_SignalHandler(int sig)

{
  TraceLog *this;
  LinuxService *pLVar1;
  
  this = G_TraceLog();
  TraceLog::sysLog(this,2,"Handling Signal %d",sig);
  switch(sig) {
  case 4:
  case 7:
  case 0x10:
  case 0x17:
  case 0x18:
  case 0x19:
  case 0x1f:
    Neof_dumpCoreFile();
                    /* WARNING: Subroutine does not return */
    exit(-1);
  case 6:
  case 0xb:
    Neof_dumpCoreFile();
    break;
  case 8:
    Neof_dumpCoreFile();
    break;
  case 0xc:
    pLVar1 = LinuxService::getInstance();
    LinuxService::SetStopReceived(pLVar1);
    break;
  case 0xf:
    pLVar1 = LinuxService::getInstance();
    (*(pLVar1->super_IPlatform)._vptr_IPlatform[9])(pLVar1);
  }
  return;
}

// Address: 0x80a3ac4
// Name: nsl::Neof_registerSignalHandlers
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:94
// Evidence: ev_cf410ef646d4ded60c07d5636235d31537c815074200393fb21d9c5006a76d6b
bool nsl::Neof_registerSignalHandlers(void)

{
  bool bVar1;
  
                    /* Unresolved local var: bool ret@[???] */
  bVar1 = Neof_registerSignalHandler(0xf,Neof_SignalHandler);
  if (bVar1) {
    bVar1 = Neof_registerSignalHandler(0xc,Neof_SignalHandler);
    if (bVar1) {
      bVar1 = Neof_registerSignalHandler(0xd,(undefined1 *)0x1);
      if (bVar1) {
        bVar1 = Neof_registerSignalHandler(0xb,Neof_SignalHandler);
        if (bVar1) {
          bVar1 = Neof_registerSignalHandler(0x13,Neof_SignalHandler);
          if (bVar1) {
            bVar1 = Neof_registerSignalHandler(8,Neof_SignalHandler);
            if (bVar1) {
              bVar1 = Neof_registerSignalHandler(5,Neof_SignalHandler);
              if (bVar1) {
                bVar1 = Neof_registerSignalHandler(4,Neof_SignalHandler);
                if (bVar1) {
                  bVar1 = Neof_registerSignalHandler(7,Neof_SignalHandler);
                  if (bVar1) {
                    bVar1 = Neof_registerSignalHandler(0x10,Neof_SignalHandler);
                    if (bVar1) {
                      bVar1 = Neof_registerSignalHandler(0x17,Neof_SignalHandler);
                      if (bVar1) {
                        bVar1 = Neof_registerSignalHandler(0x18,Neof_SignalHandler);
                        if (bVar1) {
                          bVar1 = Neof_registerSignalHandler(0x19,Neof_SignalHandler);
                          if (bVar1) {
                            bVar1 = Neof_registerSignalHandler(0x1f,Neof_SignalHandler);
                            if (bVar1) {
                              bVar1 = true;
                            }
                            else {
                              bVar1 = false;
                            }
                          }
                          else {
                            bVar1 = false;
                          }
                        }
                        else {
                          bVar1 = false;
                        }
                      }
                      else {
                        bVar1 = false;
                      }
                    }
                    else {
                      bVar1 = false;
                    }
                  }
                  else {
                    bVar1 = false;
                  }
                }
                else {
                  bVar1 = false;
                }
              }
              else {
                bVar1 = false;
              }
            }
            else {
              bVar1 = false;
            }
          }
          else {
            bVar1 = false;
          }
        }
        else {
          bVar1 = false;
        }
      }
      else {
        bVar1 = false;
      }
    }
    else {
      bVar1 = false;
    }
  }
  else {
    bVar1 = false;
  }
  return bVar1;
}

// Address: 0x80a3d26
// Name: nsl::Neof_dumpCoreFile
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:197
// Evidence: ev_9b74e70828f77cbd621e38871ecd3b89d271fac1c4d3d4279a72fbc40ed0912d
/* WARNING: Enum "__rlimit_resource": Some values do not have unique names */

void nsl::Neof_dumpCoreFile(void)

{
  rlimit local_18;
  int local_10;
  
                    /* Unresolved local var: rlimit rlp@[???]
                       Unresolved local var: int ret_val@[???] */
  local_10 = getrlimit(RLIMIT_CORE,&local_18);
  local_18.rlim_cur = 0xffffffff;
  local_10 = setrlimit(RLIMIT_CORE,&local_18);
                    /* WARNING: Subroutine does not return */
  abort();
}

// Address: 0x80a3d64
// Name: nsl::_evlog
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:217
// Evidence: ev_3b67b46733cad01134b2e2dce01e76d38af676fcbab21f2e6f18a7916cc06c81
void nsl::_evlog(LPCTSTR sz)

{
  puts(sz);
  return;
}

// Address: 0x80a3d78
// Name: nsl::LinuxService::LinuxService
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:223
// Evidence: ev_8fa026ad71b0b4250b3376d61302e82fb1ea28a3c2bea159cf51e8ae1240855c
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void LinuxService(LinuxService * this) */

void __thiscall nsl::LinuxService::LinuxService(LinuxService *this)

{
  ServiceInfo::ServiceInfo(&this->super_ServiceInfo);
  IPlatform::IPlatform(&this->super_IPlatform);
  (this->super_IPlatform)._vptr_IPlatform = (_func_int_varargs **)&PTR_checkConfigFile_0815f908;
  theInstance = this;
  (this->super_ServiceInfo).field_0x709 = 0;
  this->mbStopRecevied = false;
  return;
}

// Address: 0x80a3dbe
// Name: nsl::LinuxService::~LinuxService
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:230
// Evidence: ev_7e0dfa3b92c1f050332225a401302ad685ac02c450b91691c7da1c56503a114c
/* WARNING: Removing unreachable block (ram,0x080a3de1) */
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void ~LinuxService(LinuxService * this, int __in_chrg) */

void __thiscall nsl::LinuxService::~LinuxService(LinuxService *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  (this->super_IPlatform)._vptr_IPlatform = (_func_int_varargs **)&PTR_checkConfigFile_0815f908;
  IPlatform::~IPlatform(&this->super_IPlatform,in_stack_ffffffe8);
  return;
}

// Address: 0x80a3dee
// Name: nsl::LinuxService::~LinuxService
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:230
// Evidence: ev_23b9a1fed92a360a6870bbb18859133e4f3742a46072406f466f8b81cc15be08
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void ~LinuxService(LinuxService * this, int __in_chrg) */

void __thiscall nsl::LinuxService::~LinuxService(LinuxService *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~LinuxService(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x80a3e0c
// Name: nsl::Neof_sendTerminateSignal
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:235
// Evidence: ev_572e9bb138dd2cacb4a5b7464a580b0e3ff937f1611dd8a21bbcdcac399966c3
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */

bool nsl::Neof_sendTerminateSignal(char *ServiceName)

{
  bool bVar1;
  LinuxService *pLVar2;
  char *pcVar3;
  Script *this;
  char *pcVar4;
  int *piVar5;
  int iVar6;
  char local_118 [256];
  int local_18;
  int local_14;
  FILE *local_10;
  
                    /* Unresolved local var: int ret@[???]
                       Unresolved local var: pid_t pid@[???]
                       Unresolved local var: FILE * fp@[???]
                       Unresolved local var: char[256] file_path@[???] */
  puts("called Neof_sendTerminateSignal");
  memset(local_118,0,0x100);
  pLVar2 = LinuxService::getInstance();
  pcVar3 = ServiceInfo::getPIDFileName(&pLVar2->super_ServiceInfo);
  this = G_Script();
  pcVar4 = Script::findCharValue(this,0,0);
  sprintf(local_118,"%s/%s.pid",pcVar4,pcVar3);
  printf("killing path [%s]\n",local_118);
  local_10 = fopen(local_118,"r");
  if (local_10 == (FILE *)0x0) {
    printf(&DAT_0815f33f,local_118);
    bVar1 = false;
  }
  else {
    fscanf(local_10,"%d",&local_18);
    iVar6 = local_18;
    printf("killing [%s], PID=[%d]\n",local_118,local_18);
    if (local_18 < 1) {
      fclose(local_10);
      printf(&DAT_0815f378,local_18,iVar6);
      bVar1 = false;
    }
    else {
      local_14 = kill(local_18,0xc);
      if (local_14 == 0) {
        puts("************************************************************");
        printf("******************kill pid=\'%5d\' Success!!!***************\n",local_18,iVar6);
        puts("************************************************************");
        fclose(local_10);
        bVar1 = true;
      }
      else {
        fclose(local_10);
        printf("error, [ret = %d] called Neof_sendTerminateSignal()\n",local_14,iVar6);
        piVar5 = __errno_location();
        pcVar3 = strerror(*piVar5);
        printf(&DAT_0815f3cc,local_18,pcVar3);
        bVar1 = false;
      }
    }
  }
  return bVar1;
}

// Address: 0x80a3ff4
// Name: nsl::LinuxService::checkConfigFile
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:298
// Evidence: ev_3ca81f15998beac584c8cbde65c447d4934a2f5947678520af7a10f07506577f
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: bool checkConfigFile(LinuxService * this) */

bool __thiscall nsl::LinuxService::checkConfigFile(LinuxService *this)

{
  char *__name;
  int iVar1;
  char local_10c [264];
  
                    /* Unresolved local var: char[256] file_path@[???] */
  puts("In LinuxService::checkConfigFile");
  memset(local_10c,0,0x100);
  puts(local_10c);
  __name = ServiceInfo::getConfigFileName(&this->super_ServiceInfo);
  iVar1 = access(__name,0);
  return iVar1 == 0;
}

// Address: 0x80a406a
// Name: nsl::LinuxService::checkPIDFile
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:318
// Evidence: ev_61be7ba07a96113f43bd5277bfa6f47165ba06659de4c3db92e347852b3f7a56
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: bool checkPIDFile(LinuxService * this) */

bool __thiscall nsl::LinuxService::checkPIDFile(LinuxService *this)

{
  char *pcVar1;
  Script *this_00;
  char *pcVar2;
  int iVar3;
  char local_10c [260];
  
                    /* Unresolved local var: char[256] file_path@[???] */
  puts("In LinuxService::checkPIDFile");
  memset(local_10c,0,0x100);
  pcVar1 = ServiceInfo::getPIDFileName(&this->super_ServiceInfo);
  this_00 = G_Script();
  pcVar2 = Script::findCharValue(this_00,0,0);
  sprintf(local_10c,"%s/%s.pid",pcVar2,pcVar1);
  puts(local_10c);
  iVar3 = access(local_10c,0);
  return iVar3 == 0;
}

// Address: 0x80a412b
// Name: nsl::Neof_sendSuspendSignal
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:343
// Evidence: ev_5fcb8f3ba556e7f61867140f9cf55f351a780f8627773114ae8a9576beca490a
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */

void nsl::Neof_sendSuspendSignal(void)

{
  LinuxService *pLVar1;
  char *pcVar2;
  Script *pSVar3;
  char *pcVar4;
  char local_118 [256];
  int local_18;
  int local_14;
  FILE *local_10;
  
                    /* Unresolved local var: int ret@[???]
                       Unresolved local var: pid_t pid@[???]
                       Unresolved local var: FILE * fp@[???]
                       Unresolved local var: char[256] file_path@[???] */
  memset(local_118,0,0x100);
  pLVar1 = LinuxService::getInstance();
  pcVar2 = ServiceInfo::getPIDFileName(&pLVar1->super_ServiceInfo);
  pSVar3 = G_Script();
  pcVar4 = Script::findCharValue(pSVar3,0,0);
  sprintf(local_118,"%s/%s.pid",pcVar4,pcVar2);
  pLVar1 = LinuxService::getInstance();
  pcVar2 = ServiceInfo::getPIDFileName(&pLVar1->super_ServiceInfo);
  pSVar3 = G_Script();
  pcVar4 = Script::findCharValue(pSVar3,0,0);
  sprintf(local_118,"%s/%s.pid",pcVar4,pcVar2);
  local_10 = fopen(local_118,"r");
  if (local_10 == (FILE *)0x0) {
    printf(&DAT_0815f33f,local_118);
  }
  else {
    fscanf(local_10,"%d",&local_18);
    if (local_18 < 1) {
      fclose(local_10);
      printf(&DAT_0815f378,local_18);
    }
    else {
      local_14 = kill(local_18,0xc);
      if (local_14 < 0) {
        fclose(local_10);
        printf(&DAT_0815f4c4,local_18);
      }
      else {
        printf("SEND SUSPEND SIGNAL TO %d\n",local_18);
        fclose(local_10);
      }
    }
  }
  return;
}

// Address: 0x80a42cb
// Name: nsl::Neof_setCoreLimit
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:394
// Evidence: ev_8363fe5618bed73465d476b8cc6845d85a7a8a9fa9be8df665051e67a9813e83
/* WARNING: Enum "__rlimit_resource": Some values do not have unique names */

void nsl::Neof_setCoreLimit(void)

{
  rlimit local_18;
  int local_10;
  
                    /* Unresolved local var: rlimit rlp@[???]
                       Unresolved local var: int ret_val@[???] */
  local_10 = getrlimit(RLIMIT_CORE,&local_18);
  local_18.rlim_cur = 0xffffffff;
  setrlimit(RLIMIT_CORE,&local_18);
  return;
}

// Address: 0x80a4306
// Name: nsl::LinuxService::sendBroadCastMessage
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:403
// Evidence: ev_5887ec35524faa80b6b9ab481e49fb4875f833add4ec62aad623d2435d0c740f
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void sendBroadCastMessage(LinuxService * this, char * szMsg) */

void __thiscall nsl::LinuxService::sendBroadCastMessage(LinuxService *this,char *szMsg)

{
  return;
}

// Address: 0x80a430c
// Name: nsl::LinuxService::SendInfoMessage
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:407
// Evidence: ev_c20c0206271e8eb1366b1fb0204ae210fcfb3c8925566761d81c123e6234d835
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void SendInfoMessage(LinuxService * this, ENUM_INFOTYPE infoType) */

void __thiscall nsl::LinuxService::SendInfoMessage(LinuxService *this,ENUM_INFOTYPE infoType)

{
                    /* Unresolved local var: char[10] buf@[???] */
  return;
}

// Address: 0x80a432e
// Name: nsl::LinuxService::prepareStart
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:419
// Evidence: ev_a5367eb82f595d66cf36145894771b86ed4e5ef336fc76ca5ed657bf3d8b2741
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void prepareStart(LinuxService * this) */

void __thiscall nsl::LinuxService::prepareStart(LinuxService *this)

{
  Neof_setCoreLimit();
  Neof_registerSignalHandlers();
  return;
}

// Address: 0x80a4340
// Name: nsl::ServiceInfo::setPIDFileName
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:425
// Evidence: ev_328c2677439ab4d954e0ad94a3fdb2180d1aa72fa417d6f55bbdf0bd05673ba6
/* DWARF original prototype: void setPIDFileName(ServiceInfo * this, char * p_szPIDFileName) */

void __thiscall nsl::ServiceInfo::setPIDFileName(ServiceInfo *this,char *p_szPIDFileName)

{
  int iVar1;
  int iVar2;
  char *__src;
  char local_1c [7];
  allocator<char> local_15;
  string local_14;
  int local_10;
  
                    /* Unresolved local var: string pidFileName@[???]
                       Unresolved local var: int size@[???] */
  puts("In ServiceInfo::setPIDFileName");
  std::allocator<char>::allocator();
                    /* try { // try from 080a4373 to 080a4377 has its CatchHandler @ 080a437a */
  std::string::string(local_1c,p_szPIDFileName,(allocator *)&local_15);
  std::allocator<char>::~allocator(&local_15);
                    /* try { // try from 080a43b6 to 080a441e has its CatchHandler @ 080a449e */
  iVar1 = std::string::find_last_of(local_1c,0x815f523);
  iVar2 = std::string::find_last_of(local_1c,0x815f525);
  local_10 = (iVar1 - iVar2) + -1;
  std::string::find_last_of(local_1c,0x815f525);
  std::string::substr((uint)&local_14,(uint)local_1c);
                    /* try { // try from 080a442f to 080a4433 has its CatchHandler @ 080a4436 */
  std::string::operator=(local_1c,&local_14);
                    /* try { // try from 080a4451 to 080a449b has its CatchHandler @ 080a449e */
  std::string::~string(&local_14);
  if (p_szPIDFileName == (char *)0x0) {
    this->m_szPIDFileName[0] = '\0';
  }
  else {
    __src = (char *)std::string::c_str();
    strncpy(this->m_szPIDFileName,__src,0x100);
  }
  puts("Out ServiceInfo::setPIDFileName");
  std::string::~string(local_1c);
  return;
}

// Address: 0x80a44ce
// Name: nsl::ServiceInfo::setInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:444
// Evidence: ev_ebe031c78b70c0cdafbf6bae13e72f84fdf13d02249f794a65528d197e61f86c
/* DWARF original prototype: void setInfo(ServiceInfo * this, char * p_szServiceName, char *
   p_szDisplayName, char * p_szBinaryName, char * p_szConfigFileName) */

void __thiscall
nsl::ServiceInfo::setInfo
          (ServiceInfo *this,char *p_szServiceName,char *p_szDisplayName,char *p_szBinaryName,
          char *p_szConfigFileName)

{
  puts("In ServiceInfo::setInfo");
  if (p_szServiceName == (char *)0x0) {
    this->m_szServiceName[0] = '\0';
  }
  else {
    strncpy(this->m_szServiceName,p_szServiceName,0x100);
  }
  if (p_szDisplayName == (char *)0x0) {
    this->m_szDisplayName[0] = '\0';
  }
  else {
    strncpy(this->m_szDisplayName,p_szDisplayName,0x100);
  }
  if (p_szBinaryName == (char *)0x0) {
    this->m_szBinaryName[0] = '\0';
  }
  else {
    strncpy(this->m_szBinaryName,p_szBinaryName,0x100);
  }
  if (p_szConfigFileName == (char *)0x0) {
    this->m_szConfigFileName[0] = '\0';
  }
  else {
    strncpy(this->m_szConfigFileName,p_szConfigFileName,0x100);
    setPIDFileName(this,this->m_szConfigFileName);
  }
  puts("Out ServiceInfo::setInfo");
  return;
}

// Address: 0x80a45cd
// Name: nsl::delete_pid
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:486
// Evidence: ev_832f7e6aea8593101ecaf985e939e0a9ad9d3b44ed28b60b1d7865cdf3db4cc4
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */

bool nsl::delete_pid(void)

{
  LinuxService *pLVar1;
  char *pcVar2;
  Script *this;
  char *pcVar3;
  int iVar4;
  char local_10c [260];
  
                    /* Unresolved local var: char[256] file_path@[???] */
  memset(local_10c,0,0x100);
  pLVar1 = LinuxService::getInstance();
  pcVar2 = ServiceInfo::getPIDFileName(&pLVar1->super_ServiceInfo);
  this = G_Script();
  pcVar3 = Script::findCharValue(this,0,0);
  sprintf(local_10c,"%s/%s.pid",pcVar3,pcVar2);
  printf("delete_pid() : file[%s]\n",local_10c);
  iVar4 = unlink(local_10c);
  if (iVar4 == 0) {
    printf("delete %s\n",local_10c);
  }
  return iVar4 == 0;
}

// Address: 0x80a469a
// Name: nsl::LinuxService::processCommandLine
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:507
// Evidence: ev_0077a430b847e3ff266b45382d9aa4f6885a9ab8fa041a24c5aec3702265008c
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void processCommandLine(LinuxService * this, int argc, char * * argv,
   char * ServiceName, bool isSignalRegist) */

void __thiscall
nsl::LinuxService::processCommandLine
          (LinuxService *this,int argc,char **argv,char *ServiceName,bool isSignalRegist)

{
  bool bVar1;
  char *pcVar2;
  int iVar3;
  LinuxService *pLVar4;
  char *pcVar5;
  
                    /* Unresolved local var: char * pszCmdLine@[???]
                       Unresolved local var: bool ret@[???] */
  puts("In LinuxService::processCommandLine");
  ServiceInfo::setInfo(&this->super_ServiceInfo,"ChannelBridge","ChannelBridge",*argv,argv[1]);
  if (isSignalRegist) {
    (*(this->super_IPlatform)._vptr_IPlatform[2])(this);
  }
  (*(this->super_IPlatform)._vptr_IPlatform[0xe])(this,ServiceName);
  pcVar5 = argv[2];
  strncpy(this->m_command,pcVar5,0x1e);
  printf("ServiceName=\'%s\'\n",ServiceName);
  memset(gServiceName,0,0x14);
  strcpy(gServiceName,ServiceName);
  pcVar2 = strstr(pcVar5,"install");
  if (pcVar2 == (char *)0x0) {
    pcVar2 = strstr(pcVar5,"remove");
    if (pcVar2 == (char *)0x0) {
      pcVar2 = strstr(pcVar5,"run");
      if ((pcVar2 == (char *)0x0) && (pcVar2 = strstr(pcVar5,"test"), pcVar2 == (char *)0x0)) {
        pcVar2 = strstr(pcVar5,"start");
        if (pcVar2 == (char *)0x0) {
          pcVar2 = strstr(pcVar5,"stop");
          if (pcVar2 == (char *)0x0) {
            pcVar2 = strstr(pcVar5,"pause");
            if (pcVar2 == (char *)0x0) {
              pcVar2 = strstr(pcVar5,"mess");
              if (pcVar2 == (char *)0x0) {
                pcVar5 = strstr(pcVar5,"info");
                if (pcVar5 != (char *)0x0) {
                  (*(this->super_IPlatform)._vptr_IPlatform[0xd])(this,0);
                }
              }
              else {
                (*(this->super_IPlatform)._vptr_IPlatform[7])(this,argv[3]);
              }
            }
            else {
              Neof_sendSuspendSignal();
            }
          }
          else {
            bVar1 = Neof_sendTerminateSignal(ServiceName);
            if (bVar1) {
              puts("Neof_sendTerminateSignal return OK");
              delete_pid();
            }
            else {
              puts("Neof_sendTerminateSignal return FAIL");
            }
          }
        }
        else {
          puts(&DAT_0815f680);
          _evlog("ProcessCommandLine5");
          iVar3 = (**(this->super_IPlatform)._vptr_IPlatform)(this);
          if ((char)iVar3 != '\x01') {
            pLVar4 = getInstance();
            pcVar5 = ServiceInfo::getConfigFileName(&pLVar4->super_ServiceInfo);
            printf("There is not %s config_file\n",pcVar5);
            return;
          }
          ServiceInfo::setRunAsService(&this->super_ServiceInfo,true);
          (*(this->super_IPlatform)._vptr_IPlatform[5])(this);
        }
      }
      else {
        _evlog("ProcessCommandLine4");
        iVar3 = (**(this->super_IPlatform)._vptr_IPlatform)(this);
        if ((char)iVar3 != '\x01') {
          pLVar4 = getInstance();
          pcVar5 = ServiceInfo::getConfigFileName(&pLVar4->super_ServiceInfo);
          printf("There is not %s config_file\n",pcVar5);
          return;
        }
        iVar3 = (*(this->super_IPlatform)._vptr_IPlatform[1])(this);
        if ((char)iVar3 != '\0') {
          pLVar4 = getInstance();
          pcVar5 = ServiceInfo::getChannelName(&pLVar4->super_ServiceInfo);
          printf("Process(%s) is already operated.\n",pcVar5);
          return;
        }
        ServiceInfo::setRunAsService(&this->super_ServiceInfo,false);
        (*(this->super_IPlatform)._vptr_IPlatform[5])(this);
      }
    }
    else {
      _evlog("ProcessCommandLine3");
      (*(this->super_IPlatform)._vptr_IPlatform[4])(this);
    }
  }
  else {
    _evlog("ProcessCommandLine2");
    (*(this->super_IPlatform)._vptr_IPlatform[3])(this);
  }
  puts("Out LinuxService::processCommandLine");
  return;
}

// Address: 0x80a4a60
// Name: nsl::LinuxService::install
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:599
// Evidence: ev_d6a20e16259d94b4142c979ae937b0ec4bca30ac5070101a98951ec3411b668f
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void install(LinuxService * this) */

void __thiscall nsl::LinuxService::install(LinuxService *this)

{
  return;
}

// Address: 0x80a4a66
// Name: nsl::LinuxService::remove
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:603
// Evidence: ev_5411d3ae769e427193ec789f089a6aeaf5e541126d00a9b908f902a4b99a249d
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void remove(LinuxService * this) */

void __thiscall nsl::LinuxService::remove(LinuxService *this)

{
  return;
}

// Address: 0x80a4a6b
// Name: nsl::save_pid
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:607
// Evidence: ev_03194dc1bc51418c87da937225a6c436e0a9ad6846fc0cbc8aa3569348492d72
bool nsl::save_pid(char *pidName)

{
  bool bVar1;
  Script *this;
  char *pcVar2;
  __pid_t _Var3;
  size_t __n;
  char local_314 [512];
  char local_114 [256];
  ssize_t local_14;
  int local_10;
  
                    /* Unresolved local var: char[256] file_path@[???]
                       Unresolved local var: char[512] buf@[???]
                       Unresolved local var: ssize_t write_byte@[???]
                       Unresolved local var: int fd@[???] */
  memset(local_114,0,0x100);
  this = G_Script();
  pcVar2 = Script::findCharValue(this,0,0);
  sprintf(local_114,"%s/%s.pid",pcVar2,pidName);
  printf("pid file_path-%s\n",local_114);
  local_10 = open(local_114,0x42,0x1a4);
  if (local_10 < 0) {
    bVar1 = false;
  }
  else {
    memset(local_314,0,0x200);
    _Var3 = getpid();
    sprintf(local_314,"%ld\n",_Var3);
    __n = strlen(local_314);
    local_14 = write(local_10,local_314,__n);
    if (local_14 < 0) {
      close(local_10);
      bVar1 = false;
    }
    else {
      bVar1 = true;
    }
  }
  return bVar1;
}

// Address: 0x80a4b9d
// Name: nsl::make_dir
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:641
// Evidence: ev_ba3455727cb7e2366e05f2ff5915d4bc8e9d722b9a4483668e2e10375d58e1c7
void nsl::make_dir(char *szdir_name)

{
  DIR *pDVar1;
  
                    /* Unresolved local var: DIR * p_dir@[???] */
  puts("In make_dir");
  pDVar1 = opendir(szdir_name);
  if (pDVar1 == (DIR *)0x0) {
    mkdir(szdir_name,0x1ff);
  }
  puts("Out make_dir");
  return;
}

// Address: 0x80a4be4
// Name: nsl::LinuxService::start
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:657
// Evidence: ev_4da3f942c3367f7849fd2d5c2b5616887665a109ee06815d82a2a4145aec5108
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void start(LinuxService * this) */

void __thiscall nsl::LinuxService::start(LinuxService *this)

{
  __pid_t _Var1;
  char *pidName;
  
  puts("In LinuxService::start");
  if ((this->super_ServiceInfo).m_bRunAsService == false) {
    _evlog("Run As Non Service\n");
  }
  else {
                    /* Unresolved local var: pid_t pid@[???] */
    _evlog("Run As Service\n");
    make_dir("./pid");
    _Var1 = fork();
    if (_Var1 < 0) {
      puts("fork Fail");
      return;
    }
    if (_Var1 != 0) {
                    /* WARNING: Subroutine does not return */
      exit(0);
    }
    setsid();
    chdir("./");
    umask(0);
    (*(this->super_IPlatform)._vptr_IPlatform[0xe])(this,0);
    pidName = ServiceInfo::getPIDFileName(&this->super_ServiceInfo);
    save_pid(pidName);
  }
  puts("Out LinuxService::start");
  return;
}

// Address: 0x80a4cb8
// Name: nsl::LinuxService::main
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:697
// Evidence: ev_d5a7464897c84ce46129f364aa4936ecadf7ea2faee3b89affa885194868959c
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void main(LinuxService * this, char * service_identify) */

void __thiscall nsl::LinuxService::main(LinuxService *this,char *service_identify)

{
  char *pcVar1;
  
  puts("In LinuxService::main");
  pcVar1 = std::strstr(this->m_command,"start");
  if (pcVar1 == (char *)0x0) {
    pcVar1 = std::strstr(this->m_command,"run");
    if (pcVar1 == (char *)0x0) {
      pcVar1 = std::strstr(this->m_command,"stop");
      if (pcVar1 != (char *)0x0) {
        (*(this->super_IPlatform)._vptr_IPlatform[0xe])(this,service_identify);
        stopPending(this);
      }
    }
    else {
      (*(this->super_IPlatform)._vptr_IPlatform[0xe])(this,service_identify);
      (*(this->super_IPlatform)._vptr_IPlatform[0xf])(this,service_identify);
      (*(this->super_IPlatform)._vptr_IPlatform[0x10])(this);
    }
  }
  else {
                    /* try { // try from 080a4d02 to 080a4ddf has its CatchHandler @ 080a4de2 */
    (*(this->super_IPlatform)._vptr_IPlatform[0xe])(this,service_identify);
    (*(this->super_IPlatform)._vptr_IPlatform[0xf])(this,service_identify);
    (*(this->super_IPlatform)._vptr_IPlatform[0x10])(this);
  }
  puts("Out LinuxService::main");
  return;
}

// Address: 0x80a4e00
// Name: nsl::LinuxService::setServiceState
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:730
// Evidence: ev_bc72420fd5550a384843bc18f590a1f68603b6fae740be9b986f0793e231562a
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void setServiceState(LinuxService * this, DWORD p_State) */

void __thiscall nsl::LinuxService::setServiceState(LinuxService *this,DWORD p_State)

{
  return;
}

// Address: 0x80a4e06
// Name: nsl::LinuxService::controlStop
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:734
// Evidence: ev_7281816605facaaccd182af603c3fa129c7360ff416d1b172b52295e8c457535
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void controlStop(LinuxService * this) */

void __thiscall nsl::LinuxService::controlStop(LinuxService *this)

{
  (this->super_ServiceInfo).field_0x709 = 1;
  return;
}

// Address: 0x80a4e16
// Name: nsl::LinuxService::controlPause
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:739
// Evidence: ev_89dee684488b99779ad898269b5e3daa03921d87f1c0b7734efd7f1b866d3f7e
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void controlPause(LinuxService * this) */

void __thiscall nsl::LinuxService::controlPause(LinuxService *this)

{
  return;
}

// Address: 0x80a4e1c
// Name: nsl::LinuxService::controlContinue
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:743
// Evidence: ev_de7fa7bd0ac663bc46e555390fefa1842392e7deedac0e2c0fcd40238823f89e
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void controlContinue(LinuxService * this) */

void __thiscall nsl::LinuxService::controlContinue(LinuxService *this)

{
  return;
}

// Address: 0x80a4e22
// Name: nsl::LinuxService::setStopped
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:747
// Evidence: ev_d75aa78ce064dc17d36cfa106860fd32a772d8d955ed910b6bee701f62bc2ab8
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void setStopped(LinuxService * this) */

void __thiscall nsl::LinuxService::setStopped(LinuxService *this)

{
  return;
}

// Address: 0x80a4e28
// Name: nsl::LinuxService::stopPending
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:751
// Evidence: ev_d60867cfe5ce344a5b97386b107e04355e6e75462e0c02fc6ed5e15585c153ea
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void stopPending(LinuxService * this) */

void __thiscall nsl::LinuxService::stopPending(LinuxService *this)

{
  (*(this->super_IPlatform)._vptr_IPlatform[0x12])(this);
  return;
}

// Address: 0x80a4e42
// Name: nsl::LinuxService::setRunning
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:756
// Evidence: ev_91d07beaa2b63d1cbb1ede08403330b40a4322e6a89215d71ced3e84032ca657
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: void setRunning(LinuxService * this) */

void __thiscall nsl::LinuxService::setRunning(LinuxService *this)

{
  return;
}

// Address: 0x80a4e47
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:761
// Evidence: ev_433e491901f55499abab2ee1d541218d773d5a3846327487f5d3fa4ff706eab5
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
    if (nsl::GlobalInstance<nsl::Script>::sync == '\0') {
      nsl::GlobalInstance<nsl::Script>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<nsl::Script>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::Script>::sync,&__dso_handle);
    }
    if (nsl::GlobalInstance<nsl::TraceLog>::sync == '\0') {
      nsl::GlobalInstance<nsl::TraceLog>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock
                (&nsl::GlobalInstance<nsl::TraceLog>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::TraceLog>::sync,&__dso_handle);
    }
  }
  return;
}

// Address: 0x80a4f09
// Name: _GLOBAL__I__ZN3nsl12gServiceNameE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/LinuxService.cpp:761
// Evidence: ev_fec6b953ef7ec52fd8ebdcb3c28b937d1dcd3b4fdd5b2e4ab15bea849143cf58
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl12gServiceNameE(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

