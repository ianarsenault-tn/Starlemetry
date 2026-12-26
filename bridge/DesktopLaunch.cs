using System.Diagnostics;
using System.Runtime.InteropServices;

// A second normal launch reopens the dashboard already serving this user's session.
// Test and command-line launches keep their own ports and redirected output.
sealed class DesktopLaunch : IDisposable {
    readonly EventWaitHandle reopen;
    RegisteredWaitHandle? listener;
    public bool Primary { get; }
    int opening;

    public DesktopLaunch(string name){
        reopen=new EventWaitHandle(false,EventResetMode.AutoReset,@"Local\"+name,out bool created);
        Primary=created;
        if(!created)reopen.Set();
    }

    public void Listen(Action open){
        listener=ThreadPool.RegisterWaitForSingleObject(reopen,(_,_)=>{
            if(Interlocked.Exchange(ref opening,1)!=0)return;
            try{open();}finally{Volatile.Write(ref opening,0);}
        },null,Timeout.Infinite,false);
        reopen.Set();
    }

    public static void Browser(string url){
        try{
            using var browser=Process.Start(new ProcessStartInfo(url){UseShellExecute=true});
        }catch(Exception){
            Notice("Open this address in your browser on this PC:\n\n"+url);
        }
    }

    [DllImport("user32.dll",CharSet=CharSet.Unicode)]
    static extern int MessageBoxW(IntPtr owner,string message,string title,uint flags);
    public static void Notice(string message){
        if(OperatingSystem.IsWindows())MessageBoxW(IntPtr.Zero,message,"Starlemetry",0x40);
    }
    public void Dispose(){
        listener?.Unregister(null);
        reopen.Dispose();
    }
}
