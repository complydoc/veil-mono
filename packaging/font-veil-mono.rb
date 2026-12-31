# typed: strict
# frozen_string_literal: true

cask "font-veil-mono" do
  version "0.1.0"
  sha256 "aef87ed33acb171b87ba01dd7b7353488e9870c35f2a9d0050b509d9243926b3"

  url "https://complydoc.io/veil-mono/VeilMono-#{version}.zip"
  name "Veil Mono"
  desc "Monospace font that marks private details, secrets and hidden characters"
  homepage "https://complydoc.io/veil-mono/"

  font "VeilMono-Highlight.ttf"
  font "VeilMono-Redact.ttf"
end
