{ pkgs }: {
  deps = [
    pkgs.ffmpeg-full
    pkgs.python310
    pkgs.python310Packages.pip
  ];
}
