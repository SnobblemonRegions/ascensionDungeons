package com.ascensiondungeons.run;
import org.junit.jupiter.api.Test;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
class AuthoredVictoryProofTest {
 final UUID owner=UUID.randomUUID(),boss=UUID.randomUUID();
 AuthoredVictoryProof proof(){var p=new AuthoredVictoryProof(List.of(owner));p.boss(boss);return p;}
 @Test void actualNativeTerminalUnlocksOnlyThatBoss(){var p=proof();assertFalse(p.defeated(boss));assertTrue(p.terminal(owner,boss,UUID.randomUUID(),true,true,4,true));assertTrue(p.defeated(boss));assertFalse(p.defeated(UUID.randomUUID()));}
 @Test void entityDeathWithoutCertifiedTerminalNeverUnlocks(){var p=proof();assertFalse(p.terminal(owner,boss,UUID.randomUUID(),true,true,4,false));assertFalse(p.defeated(boss));}
 @Test void outsidersAndUnknownTargetsDenied(){var p=proof();assertFalse(p.terminal(UUID.randomUUID(),boss,UUID.randomUUID(),true,true,4,true));assertFalse(p.terminal(owner,UUID.randomUUID(),UUID.randomUUID(),true,true,4,true));}
 @Test void cancellationAbsorptionAndUnobservedDamageDenied(){var p=proof();assertFalse(p.terminal(owner,boss,UUID.randomUUID(),false,true,4,true));assertFalse(p.terminal(owner,boss,UUID.randomUUID(),true,false,4,true));for(double amount:new double[]{0,-1,Double.NaN,Double.POSITIVE_INFINITY})assertFalse(p.terminal(owner,boss,UUID.randomUUID(),true,true,amount,true));}
 @Test void receiptReplayCannotUnlockAnotherBoss(){var p=proof();var other=UUID.randomUUID();p.boss(other);var receipt=UUID.randomUUID();assertTrue(p.terminal(owner,boss,receipt,true,true,4,true));assertFalse(p.terminal(owner,other,receipt,true,true,4,true));assertFalse(p.terminal(owner,boss,UUID.randomUUID(),true,true,4,true));}
 @Test void partyFrozenAndBossCatalogBounded(){var roster=new ArrayList<>(List.of(owner));var p=new AuthoredVictoryProof(roster);roster.clear();p.boss(boss);assertTrue(p.terminal(owner,boss,UUID.randomUUID(),true,true,4,true));for(int i=1;i<32;i++)p.boss(UUID.randomUUID());assertThrows(IllegalStateException.class,()->p.boss(UUID.randomUUID()));assertThrows(IllegalArgumentException.class,()->new AuthoredVictoryProof(List.of(owner,owner)));}
}
