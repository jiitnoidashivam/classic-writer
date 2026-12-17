#ifdef __i386__
#define WINAPI __attribute__((stdcall))
#else
#define WINAPI
#endif
typedef unsigned short W;
extern W * WINAPI GetCommandLineW(void);
extern W ** WINAPI CommandLineToArgvW(W*,int*);
extern void WINAPI ExitProcess(unsigned);
extern int Py_Main(int,W**);
static W *args[32780];
void start(void){
 int count=0;
 W **input=CommandLineToArgvW(GetCommandLineW(),&count);
 if(!input || count<1 || count>32767)ExitProcess(1);
 args[0]=input[0];args[1]=(W*)L"-B";args[2]=(W*)L"-m";args[3]=(W*)L"startup";
 for(int i=1;i<count;i++)args[i+3]=input[i];
 ExitProcess(Py_Main(count+3,args));
}
