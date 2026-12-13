using MediaBrowser.Common.Configuration;
using MediaBrowser.Common.Plugins;
using MediaBrowser.Model.Plugins;
using MediaBrowser.Model.Serialization;

namespace Jellyfin.Plugin.CollectionFirst;

public sealed class Configuration : BasePluginConfiguration
{
    public bool Enabled { get; set; } = true;
    internal static bool Active => Plugin.Instance?.Configuration.Enabled == true;
}

public sealed class Plugin
    : BasePlugin<Configuration>, IHasWebPages
{
    internal static Plugin? Instance { get; private set; }
    public Plugin(IApplicationPaths paths, IXmlSerializer xml) : base(paths, xml) => Instance = this;

    public override Guid Id => new("59b26f27-3d3a-4137-a4f5-e7b9d93fe9bf");
    public override string Name => "Collection en premier";
    public override string Description => "Priorité aux films de la même collection dans les suggestions.";

    public IEnumerable<PluginPageInfo> GetPages()
    {
        yield return new PluginPageInfo
        {
            Name = "collectionFirst",
            EmbeddedResourcePath = "Jellyfin.Plugin.CollectionFirst.dashboard.html",
            EnableInMainMenu = true,
            MenuSection = "server",
            MenuIcon = "movie_filter",
            DisplayName = Name
        };
    }
}
