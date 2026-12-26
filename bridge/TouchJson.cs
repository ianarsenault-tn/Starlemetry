using System.Text.Json;

// Only translate failures while reading the request. Cancellation, SDK and
// storage errors must not be mistaken for a malformed command.
static class TouchJson
{
    public static async Task<(T? Value, IResult? Error)> Read<T>(HttpContext ctx) where T : class
    {
        if (!ctx.Request.HasJsonContentType()) return (null, Results.StatusCode(415));
        try {
            var value = await ctx.Request.ReadFromJsonAsync<T>(ctx.RequestAborted);
            return value == null ? (null, Results.BadRequest()) : (value, null);
        }
        catch (BadHttpRequestException e) { return (null, Results.StatusCode(e.StatusCode)); }
        catch (JsonException) { return (null, Results.BadRequest()); }
        catch (InvalidOperationException e) when (e.InnerException is ArgumentException) {
            return (null, Results.StatusCode(415)); // Unsupported charset.
        }
    }
}
