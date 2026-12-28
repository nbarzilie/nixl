// SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
// SPDX-License-Identifier: Apache-2.0

use nixl_sys::BuildInfo;

pub(super) fn check() -> Result<(), String> {
    // Stub builds and pre-metadata development installs have no expected ID.
    if let Some(expected) = BuildInfo::compiled() {
        compare(expected, BuildInfo::loaded())?;
    }
    Ok(())
}

fn compare(expected: BuildInfo, loaded: Option<BuildInfo>) -> Result<(), String> {
    let Some(actual) = loaded else {
        return Err(format!(
            "NSClient requires NIXL {}, but the loaded libnixl_common has no build metadata",
            expected.version
        ));
    };
    let different_commit = matches!(
        (expected.git_hash, actual.git_hash),
        (Some(a), Some(b)) if a != b
    );
    if expected.version != actual.version || different_commit {
        return Err(format!(
            "NSClient was built for NIXL {} ({}), but loaded libnixl_common {} ({})",
            expected.version,
            expected.git_hash.unwrap_or("unknown"),
            actual.version,
            actual.git_hash.unwrap_or("unknown"),
        ));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    const EXPECTED: BuildInfo = BuildInfo {
        version: "1.6.0",
        git_hash: Some("01234567"),
    };

    #[test]
    fn accepts_matching_versions_when_either_revision_is_unknown() {
        let unknown = BuildInfo {
            git_hash: None,
            ..EXPECTED
        };
        for pair in [
            (EXPECTED, EXPECTED),
            (EXPECTED, unknown),
            (unknown, EXPECTED),
            (unknown, unknown),
        ] {
            compare(pair.0, Some(pair.1)).unwrap();
        }
    }

    #[test]
    fn rejects_wrong_version_even_without_a_revision() {
        let old = BuildInfo {
            version: "1.5.0",
            git_hash: None,
        };
        let error = compare(EXPECTED, Some(old)).unwrap_err();
        assert!(error.contains("1.5.0") && error.contains("1.6.0"));
    }

    #[test]
    fn rejects_different_known_revisions_or_missing_getter() {
        let other = BuildInfo {
            git_hash: Some("abcdef12"),
            ..EXPECTED
        };
        let error = compare(EXPECTED, Some(other)).unwrap_err();
        assert!(error.contains("01234567") && error.contains("abcdef12"));
        assert!(
            compare(EXPECTED, None)
                .unwrap_err()
                .contains("no build metadata")
        );
    }
}
