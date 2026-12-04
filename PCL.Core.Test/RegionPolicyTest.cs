using Microsoft.VisualStudio.TestTools.UnitTesting;
using PCL.Core.App.Region;
using PCL.UI.Bridges;

namespace PCL.Core.Test;

[TestClass]
public class RegionPolicyTest
{
    [TestMethod]
    [DataRow("CN", "China Standard Time")]
    [DataRow("CN", "Asia/Shanghai")]
    [DataRow("CN", "PRC")]
    [DataRow("156", "China Standard Time")]
    [DataRow("156", "Asia/Shanghai")]
    [DataRow("CN", "Tokyo Standard Time")]
    [DataRow("US", "China Standard Time")]
    [DataRow("JP", "Tokyo Standard Time")]
    public void RegionSignalsNeverRestrict(string geo, string timeZone)
    {
        var result = RegionPolicy.Evaluate(Signals(geo, timeZone));
        Assert.AreEqual(RegionClassification.Other, result.Classification);
        Assert.IsFalse(result.IsRestricted);
    }

    [TestMethod]
    public void MissingSignalsDoNotRestrict()
    {
        var result = RegionPolicy.Evaluate(new RegionSignals(null, false, null, false));
        Assert.AreEqual(RegionClassification.Other, result.Classification);
        Assert.IsFalse(result.IsRestricted);
    }

    [TestMethod]
    public void UnavailableRegionDoesNotRestrictEvenWithChinaTimeZone()
    {
        var result = RegionPolicy.Evaluate(new RegionSignals(null, false, "China Standard Time", true));
        Assert.AreEqual(RegionClassification.Other, result.Classification);
        Assert.IsFalse(result.IsRestricted);
    }

    [TestMethod]
    public void MainlandAssessmentIsNeverRestricted()
    {
        var assessment = new RegionAssessment(RegionClassification.Mainland, "manual");
        Assert.IsFalse(assessment.IsRestricted);
    }

    [TestMethod]
    public void RestrictedFeaturesAlwaysAllowInFork()
    {
        Assert.IsFalse(RestrictedFeatures.IsRestricted);
        Assert.IsTrue(RestrictedFeatures.Check("minecraft-install"));
        Assert.IsTrue(RestrictedFeatures.Check("modpack-install"));
        RestrictedFeatures.ThrowIfRestricted("minecraft-install");

        var bridge = new RestrictedFeaturesBridge();
        Assert.IsFalse(bridge.IsRestricted);
        Assert.IsTrue(bridge.Check("minecraft-install"));
        Assert.IsTrue(bridge.Check("minecraft-repair"));
        bridge.ThrowIfRestricted("minecraft-install");
    }

    private static RegionSignals Signals(string? geo, string? timeZone) =>
        new(geo, true, timeZone, true);
}
