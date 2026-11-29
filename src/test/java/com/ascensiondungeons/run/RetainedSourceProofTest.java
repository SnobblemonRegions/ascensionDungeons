package com.ascensiondungeons.run;
import com.google.gson.JsonObject;
import org.junit.jupiter.api.*;
import org.junit.jupiter.api.io.TempDir;
import java.io.IOException;
import java.nio.file.*;
import java.util.UUID;
import static org.junit.jupiter.api.Assertions.*;
/** Pure disk-proof tests; no Minecraft types. Holds are written by hand so the test does not depend on free disk space. */
class RetainedSourceProofTest {
 @TempDir Path world;
 private final UUID run=UUID.randomUUID();private final UUID epoch=UUID.randomUUID();
 private Path folder;
 private static final String DEFINITIONS="a".repeat(64);
 @BeforeEach void fixture()throws IOException{
  folder=Files.createDirectories(world.resolve("dimensions").resolve("fantasy").resolve("gilded_run_"+run));
  marker("water",419,"B1_PERSISTENT",run,2);hold(run,"fantasy:gilded_run_"+run,10,64,20);region(0,0);
 }
 private void marker(String dungeon,long seed,String mode,UUID owner,int schema)throws IOException{var tag=new JsonObject();tag.addProperty("schema",schema);tag.addProperty("run",owner.toString());tag.addProperty("dungeon",dungeon);tag.addProperty("seed",seed);tag.addProperty("mode",mode);Files.writeString(folder.resolve(SettlementRetention.SOURCE_MARKER),tag.toString());}
 private void hold(UUID owner,String dimension,int x,int y,int z)throws IOException{var tag=new JsonObject();tag.addProperty("schema",1);tag.addProperty("run",owner.toString());tag.addProperty("epoch",epoch.toString());tag.addProperty("dimension",dimension);tag.addProperty("x",x);tag.addProperty("y",y);tag.addProperty("z",z);tag.addProperty("definitions",DEFINITIONS);Files.writeString(folder.resolve(SettlementRetention.HOLD),tag.toString());}
 private void region(int rx,int rz)throws IOException{var directory=Files.createDirectories(folder.resolve("region"));Files.write(directory.resolve("r."+rx+"."+rz+".mca"),new byte[]{1});}
 private RetainedSourceProof.Source inspect()throws IOException{return RetainedSourceProof.inspect(world,run,"water"::equals);}
 private void refused(String why){assertThrows(IOException.class,this::inspect,why);}

 @Test void validRetainedSourceReturnsOriginalMarkerHoldAndRegion()throws IOException{
  var source=inspect();
  assertEquals(new RetainedSourceProof.Marker(run,"water",419),source.marker());
  assertEquals(run,source.hold().run());assertEquals(epoch,source.hold().epoch());
  assertEquals(folder.resolve("region").resolve("r.0.0.mca"),source.region());
 }
 @Test void regionIsDerivedFromTheHoldChunkIncludingNegativeCoordinates()throws IOException{
  hold(run,"fantasy:gilded_run_"+run,-1,64,-513);region(-1,-2);
  assertEquals(folder.resolve("region").resolve("r.-1.-2.mca"),inspect().region());
 }
 @Test void missingOrForeignMarkerNeverReconstructsAGenerator()throws IOException{
  var path=folder.resolve(SettlementRetention.SOURCE_MARKER);
  marker("water",419,"B1_PERSISTENT",UUID.randomUUID(),2);refused("marker for another run");
  marker("water",419,"TEMPORARY",run,2);refused("temporary world marker");
  marker("water",419,"B1_PERSISTENT",run,1);refused("old schema");
  marker("unknown-dungeon",419,"B1_PERSISTENT",run,2);refused("dungeon outside the authored catalogue");
  Files.writeString(path,"{\"schema\":2,\"run\":\""+run+"\",\"dungeon\":\"water\",\"seed\":419,\"mode\":\"B1_PERSISTENT\",\"extra\":1}");refused("unexpected field");
  Files.writeString(path,"{\"schema\":2,\"run\":\""+run+"\",\"dungeon\":\"water\",\"seed\":4.5,\"mode\":\"B1_PERSISTENT\"}");refused("non-integer seed");
  Files.writeString(path,"x".repeat(5000));refused("unbounded marker");
  Files.delete(path);refused("missing marker");
 }
 @Test void holdMustExistAndMatchTheRunAndDimension()throws IOException{
  hold(UUID.randomUUID(),"fantasy:gilded_run_"+run,10,64,20);refused("hold for another run");
  hold(run,"fantasy:gilded_run_"+UUID.randomUUID(),10,64,20);refused("hold for another dimension");
  Files.delete(folder.resolve(SettlementRetention.HOLD));refused("no hold");
  Files.writeString(folder.resolve(SettlementRetention.HOLD),"{broken");refused("corrupt hold");
 }
 @Test void savedRegionMustExistForTheHeldChunk()throws IOException{
  Files.delete(folder.resolve("region").resolve("r.0.0.mca"));refused("no region file for the chunk");
  hold(run,"fantasy:gilded_run_"+run,32*16,64,0);refused("region of the held chunk was never saved");
  Files.write(folder.resolve("region").resolve("r.1.0.mca"),new byte[0]);refused("empty region file");
 }
 @Test void missingSourceFolderOrUnknownRunIsRefusedWithoutCreatingAnything()throws IOException{
  var other=UUID.randomUUID();
  assertThrows(IOException.class,()->RetainedSourceProof.inspect(world,other,"water"::equals));
  assertFalse(Files.exists(world.resolve("dimensions").resolve("fantasy").resolve("gilded_run_"+other)));
 }
 @Test void symlinkedSourceFolderIsRefused()throws IOException{
  var real=Files.move(folder,world.resolve("elsewhere"));
  try{Files.createSymbolicLink(folder,real);}catch(UnsupportedOperationException|IOException|SecurityException unavailable){Assumptions.abort("symbolic links are not permitted here");}
  refused("symlinked source folder");
 }
 @Test void symlinkedRegionFolderIsRefused()throws IOException{
  var region=folder.resolve("region");var real=Files.move(region,folder.resolve("region-real"));
  try{Files.createSymbolicLink(region,real);}catch(UnsupportedOperationException|IOException|SecurityException unavailable){Assumptions.abort("symbolic links are not permitted here");}
  refused("symlinked region folder");
 }
}
