using System;
using PCL.Core.Platform;

namespace PCL.Core.App.Region;

public enum RegionClassification
{
    Unknown,
    Other,
    Mainland
}

public sealed record RegionSignals(
    string? GeoName,
    bool GeoNameAvailable,
    string? TimeZoneId,
    bool TimeZoneAvailable);

public sealed record RegionAssessment(RegionClassification Classification, string Reason)
{
    public bool IsRestricted => false;
}

public static class RegionPolicy
{
    public static RegionAssessment Evaluate(RegionSignals signals)
    {
        ArgumentNullException.ThrowIfNull(signals);
        return new RegionAssessment(
            RegionClassification.Other,
            "region-restriction-disabled");
    }

    public static RegionSignals ReadWindowsSignals()
    {
        return ApplicationRuntime.Current.Platform.Region.ReadSignals();
    }
}