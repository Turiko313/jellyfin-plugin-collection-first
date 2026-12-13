using MediaBrowser.Controller;
using MediaBrowser.Controller.Collections;
using MediaBrowser.Controller.Dto;
using MediaBrowser.Controller.Entities;
using MediaBrowser.Controller.Entities.Movies;
using MediaBrowser.Controller.Library;
using MediaBrowser.Controller.Plugins;
using MediaBrowser.Model.Dto;
using MediaBrowser.Model.Querying;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Filters;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;

namespace Jellyfin.Plugin.CollectionFirst;

public sealed class Registration : IPluginServiceRegistrator
{
    public void RegisterServices(IServiceCollection services, IServerApplicationHost applicationHost)
        => services.PostConfigure<MvcOptions>(options => options.Filters.Add(new SuggestionFilter()));
}

public sealed class SuggestionFilter : IAsyncActionFilter
{
    public async Task OnActionExecutionAsync(ActionExecutingContext context, ActionExecutionDelegate next)
    {
        var result = await next().ConfigureAwait(false);
        if (result.Exception != null || result.Canceled ||
            !context.ActionDescriptor.RouteValues.TryGetValue("action", out var action) || action is not ("GetSimilarItems" or "GetSimilarMovies") ||
            result.Result is not ObjectResult { Value: QueryResult<BaseItemDto> original } response)
            return;

        try
        {
            if (!Configuration.Active) return;
            var services = context.HttpContext.RequestServices;
            var args = context.ActionArguments;
            if (args["itemId"] is not Guid id ||
                !Guid.TryParse(context.HttpContext.User.FindFirst("Jellyfin-UserId")?.Value, out var profile)
                || profile == Guid.Empty || (args.TryGetValue("userId", out var requested) && requested is Guid other && other != profile))
                return;
            var user = services.GetRequiredService<IUserManager>().GetUserById(profile);
            var library = services.GetRequiredService<ILibraryManager>();
            if (user == null || library.GetItemById(id) is not Movie current || !current.IsVisible(user)) return;
            var limit = args.TryGetValue("limit", out var count) && count is int max ? max : Math.Max(12, original.Items.Count);
            if (limit <= 0) return;

            var boxes = services.GetRequiredService<ICollectionManager>().GetCollectionsContainingItem(user, id)
                .Where(b => b.IsVisible(user))
                .OrderByDescending(b => b.ProviderIds.ContainsKey("Tmdb"))
                .ThenBy(b => b.SortName, StringComparer.OrdinalIgnoreCase).ThenBy(b => b.Id);
            var seen = new HashSet<Guid> { id };
            var priority = new List<BaseItem>();
            foreach (var box in boxes)
            {
                var rows = box.GetItems(new InternalItemsQuery(user) { ParentId = box.Id, Recursive = false }).Items;
                if (!rows.Any(x => x.Id == id)) continue;
                foreach (var film in rows.OfType<Movie>())
                {
                    if (film.IsVirtualItem || film.IsPlaceHolder || !film.IsVisible(user) || !seen.Add(film.Id)) continue;
                    priority.Add(film);
                    if (priority.Count == limit) break;
                }
                if (priority.Count == limit) break;
            }
            if (priority.Count == 0) return;

            var fields = args.TryGetValue("fields", out var value) && value is IEnumerable<ItemFields> selected
                ? selected.ToArray() : Array.Empty<ItemFields>();
            var options = new DtoOptions { Fields = fields, EnableImages = true, EnableUserData = true };
            var front = services.GetRequiredService<IDtoService>().GetBaseItemDtos(priority, options, user);
            var ordered = front.Concat(original.Items).Where(x => x.Id != id).DistinctBy(x => x.Id).Take(limit).ToArray();
            response.Value = new QueryResult<BaseItemDto>(ordered);
        }
        catch (Exception ex)
        {
            context.HttpContext.RequestServices.GetRequiredService<ILogger<SuggestionFilter>>().LogWarning("Collection en premier : suggestions natives conservées ({Type}).", ex.GetType().Name);
        }
    }
}
