// Facts about the site that appear in many places. The name may change: change it here only.
export const SITE_NAME = "Foulmouth";
export const SITE_TAGLINE = "An open dictionary of swearing, slang and slurs";
export const LICENSE_URL = "https://creativecommons.org/publicdomain/zero/1.0/";
export const SLURS_POLICY_PATH = "/why-slurs/";
// The public GitHub repository (https://github.com/owner/name). The full corpus is published there as
// release files (DECISIONS #22). Unset until the repository exists; a public build refuses to run
// without it, because /data/ would have nowhere to send people.
export const SOURCE_REPO: string | undefined = "https://github.com/bebhuvan/foulmouth";

export function releaseFile(name: string): string | undefined {
  return SOURCE_REPO && `${SOURCE_REPO}/releases/latest/download/${name}`;
}
