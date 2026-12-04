namespace PCL.UI.Bridges;

/// <summary>区域限制功能：当前分支已移除中国大陆地区限制，始终放行。</summary>
public sealed class RestrictedFeaturesBridge : IRestrictedFeatures
{
    public bool IsRestricted => false;

    public bool Check(string feature) => true;

    public void ThrowIfRestricted(string feature)
    {
    }
}