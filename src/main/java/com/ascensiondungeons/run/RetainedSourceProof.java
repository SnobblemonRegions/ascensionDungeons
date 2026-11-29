package com.ascensiondungeons.run;
import com.google.gson.*;
import java.io.IOException;
import java.nio.file.*;
import java.util.*;
import java.util.function.Predicate;
/**
 * Disk-only validation of a retained persistent source world before an operator may reopen it. No Minecraft types, no writes,
 * no item data. A refusal is an IOException whose message is safe to show an operator.
 * Everything is derived from the world root plus the run id: callers can never supply a folder path.
 */
public final class RetainedSourceProof {
 private RetainedSourceProof(){}
 /** The original dungeon identity written by FantasyRunHost.writeMarker (schema 2, B1_PERSISTENT). Never current user arguments. */
 public record Marker(UUID run,String dungeon,long seed){}
 public record Source(Path folder,Marker marker,SettlementRetention.Hold hold,Path region){}
 private static final Set<String> MARKER_KEYS=Set.of("schema","run","dungeon","seed","mode");
 private static IOException refuse(String why){return new IOException(why);}
 private static void plainDirectory(Path path,String what)throws IOException{if(Files.isSymbolicLink(path)||!Files.isDirectory(path,LinkOption.NOFOLLOW_LINKS))throw refuse(what+" is missing or not a plain directory");}
 /** Expected location: &lt;world&gt;/dimensions/fantasy/gilded_run_&lt;run&gt;. */
 public static String dimension(UUID run){return "fantasy:gilded_run_"+run;}
 public static Source inspect(Path worldRoot,UUID run,Predicate<String> knownDungeon)throws IOException{
  Objects.requireNonNull(run);
  Path root;try{root=worldRoot.toRealPath();}catch(IOException error){throw refuse("World root is unavailable");}
  var dimensions=root.resolve("dimensions");var namespace=dimensions.resolve("fantasy");var folder=namespace.resolve("gilded_run_"+run);
  plainDirectory(dimensions,"dimensions folder");plainDirectory(namespace,"fantasy folder");plainDirectory(folder,"source folder");
  // Canonical check: any symlink or junction in any ancestor makes the real path differ from the expected one.
  if(!folder.toRealPath().equals(folder))throw refuse("Source folder is not at its canonical location");
  var marker=readMarker(folder,run,knownDungeon);
  var hold=SettlementRetention.inspect(folder).orElseThrow(()->refuse("No settlement hold; nothing proves this source is retained"));
  if(!hold.run().equals(run)||!hold.dimension().equals(dimension(run)))throw refuse("Settlement hold does not match this run/dimension");
  int chunkX=Math.floorDiv(hold.x(),16),chunkZ=Math.floorDiv(hold.z(),16);
  var regionDirectory=folder.resolve("region");plainDirectory(regionDirectory,"region folder");
  var region=regionDirectory.resolve("r."+(chunkX>>5)+"."+(chunkZ>>5)+".mca");
  if(Files.isSymbolicLink(region)||!Files.isRegularFile(region,LinkOption.NOFOLLOW_LINKS)||Files.size(region)<=0)throw refuse("Saved region file for the source chunk is missing; refusing to load or generate");
  if(!region.toRealPath().startsWith(folder))throw refuse("Region file escapes the source folder");
  return new Source(folder,marker,hold,region);
 }
 static Marker readMarker(Path folder,UUID run,Predicate<String> knownDungeon)throws IOException{
  var path=folder.resolve(SettlementRetention.SOURCE_MARKER);
  if(Files.isSymbolicLink(path)||!Files.isRegularFile(path,LinkOption.NOFOLLOW_LINKS))throw refuse("Original source marker is missing");
  if(Files.size(path)>4096)throw refuse("Source marker is not bounded");
  try{
   var tag=JsonParser.parseString(Files.readString(path)).getAsJsonObject();
   if(!tag.keySet().equals(MARKER_KEYS))throw new IllegalArgumentException("marker keys");
   if(exact(tag,"schema")!=2||!tag.get("mode").getAsString().equals("B1_PERSISTENT")||!tag.get("run").getAsString().equals(run.toString()))throw new IllegalArgumentException("marker identity");
   var dungeon=tag.get("dungeon").getAsString();if(!knownDungeon.test(dungeon))throw new IllegalArgumentException("unknown dungeon");
   return new Marker(run,dungeon,exact(tag,"seed"));
  }catch(RuntimeException error){throw new IOException("Original source marker is invalid or foreign; never regenerate from current settings",error);}
 }
 private static long exact(JsonObject tag,String key){var value=tag.get(key);if(value==null||!value.isJsonPrimitive()||!value.getAsJsonPrimitive().isNumber())throw new IllegalArgumentException(key);return value.getAsBigDecimal().toBigIntegerExact().longValueExact();}
}
