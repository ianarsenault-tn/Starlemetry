using System;

internal static class SetupTicket {
    // Older dashboards send three arguments. New ones must still be waiting
    // for this exact attempt, even if Windows delayed its security prompt.
    internal static bool ConfirmLaunch(string ticket){
        Guid id;
        if(!Guid.TryParseExact(ticket,"N",out id))return false;
        string name=@"Local\Starlemetry.Update."+id.ToString("N");
        try{
            using(var permit=System.Threading.EventWaitHandle.OpenExisting(name+".go"))
            using(var arrived=System.Threading.EventWaitHandle.OpenExisting(name+".ready")){
                arrived.Set();
                return permit.WaitOne(15000);
            }
        }catch(System.Threading.WaitHandleCannotBeOpenedException){return false;}
        catch(UnauthorizedAccessException){return false;}
    }
}
