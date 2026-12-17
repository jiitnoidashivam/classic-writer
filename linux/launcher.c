#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <limits.h>
static char root[PATH_MAX];
static char *join(const char *s) {
    char *value=NULL;
    if(asprintf(&value,"%s/%s",root,s)<0) exit(1);
    return value;
}
int main(int argc,char **argv) {
    ssize_t n=readlink("/proc/self/exe",root,sizeof(root)-1);
    if(n<0 || n>=sizeof(root)-1)return 1;
    root[n]=0;*strrchr(root,'/')=0;
    setenv("CW_HOME",root,1);
    setenv("PYTHONHOME",root,1);
    setenv("PYTHONPATH",join("modules"),1);
    setenv("PYTHONNOUSERSITE","1",1);
    setenv("PYTHONDONTWRITEBYTECODE","1",1);
    setenv("LD_LIBRARY_PATH",join("lib"),1);
    setenv("QT_PLUGIN_PATH",join("plugins"),1);
    setenv("QT_QPA_PLATFORM_PLUGIN_PATH",join("plugins/platforms"),1);
    setenv("TESSDATA_PREFIX",join("tessdata"),1);
    setenv("ANTIWORDHOME",join("antiword"),1);
    char *path=NULL;
    if(asprintf(&path,"%s/bin:%s",root,getenv("PATH")?getenv("PATH"):"/usr/bin:/bin")<0)return 1;
    setenv("PATH",path,1);
    char **args=calloc(argc+5,sizeof(char*));
    if(!args)return 1;
    args[0]=join("bin/python3.13");args[1]="-S";args[2]="-B";args[3]=join("app/editor.py");
    for(int i=1;i<argc;i++)args[i+3]=argv[i];
    execv(args[0],args);perror("Classic Writer");return 1;
}
