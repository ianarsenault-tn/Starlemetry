// Exercise Windows shell execution and the two-process handshake. This program
// can only launch its own apphost and contains no install or download code.
static class Program {
    internal const string AppVersion="ShellCheck";
    static async Task<int> Main(string[] args){
        try{
            var home=Path.TrimEndingDirectorySeparator(AppContext.BaseDirectory);
            if(args.Length!=0){
                if(args.Length!=4||args[0]!="--update"||args[1]!=home||
                    !int.TryParse(args[2],out var pid)||pid<=0||pid==Environment.ProcessId)return 2;
                return SetupTicket.ConfirmLaunch(args[3])?0:1;
            }
            var path=Environment.ProcessPath!;
            if(!string.Equals(Path.GetFileName(path),"ShellCheck.exe",StringComparison.OrdinalIgnoreCase))return 2;
            using var download=File.Open(path,FileMode.Open,FileAccess.Read,FileShare.Read);
            using var limit=new CancellationTokenSource(TimeSpan.FromSeconds(25));
            var token=limit.Token;
            string ticket=Guid.NewGuid().ToString("N");
            var name=@"Local\Starlemetry.Update."+ticket;
            using(var ready=new EventWaitHandle(false,EventResetMode.ManualReset,name+".ready"))
            using(var go=new EventWaitHandle(false,EventResetMode.ManualReset,name+".go"))
            using(var child=await WindowsSetup.Start(path,ticket,token).WaitAsync(token)){
                if(!ready.WaitOne(8000)||child.HasExited)return 3;
                go.Set();
                await child.WaitForExitAsync(token);
                if(child.ExitCode!=0)return 4;
            }
            Console.WriteLine("PASS Windows shell, verification lock, child ready and parent approval");
            using var late=await WindowsSetup.Start(path,ticket,token).WaitAsync(token);
            await late.WaitForExitAsync(token);
            if(late.ExitCode!=1)return 5;
            Console.WriteLine("PASS Windows shell, expired ticket refused");
            return 0;
        }catch(Exception e){Console.Error.WriteLine(e);return 6;}
    }
}
