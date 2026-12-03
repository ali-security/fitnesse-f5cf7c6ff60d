# Sealed build: source this to install the JDK tarball in $SEAL_JDK_URL and switch to it.
# Travis can no longer provision the oraclejdk9 / oraclejdk8 legs upstream used.
if [ -n "$SEAL_JDK_URL" ]; then
  mkdir -p "$HOME/seal-jdk"
  curl -fsSL "$SEAL_JDK_URL" | tar xz -C "$HOME/seal-jdk"
  SEAL_JDK_HOME="$(dirname "$(dirname "$(find "$HOME/seal-jdk" -path '*/bin/javac' | head -n 1)")")"
  # JDK 9.0.4 ships a 2018 cacerts that no longer validates today's TLS chains
  # (Gradle wrapper / Maven Central downloads): reuse the image JDK's current one.
  for src in "$JAVA_HOME/jre/lib/security/cacerts" "$JAVA_HOME/lib/security/cacerts" /etc/ssl/certs/java/cacerts; do
    if [ -f "$src" ] && [ -f "$SEAL_JDK_HOME/lib/security/cacerts" ]; then
      cp -L "$src" "$SEAL_JDK_HOME/lib/security/cacerts"
      break
    fi
  done
  export JAVA_HOME="$SEAL_JDK_HOME"
  export PATH="$JAVA_HOME/bin:$PATH"
fi
