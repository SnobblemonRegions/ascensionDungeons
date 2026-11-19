package com.ascensiondungeons.run;

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class CombatTuningTest {
    @Test void defaultsPreserveDamageAndMoveCooldowns(){
        var tuning=new RunConfig().combatTuning();
        assertEquals(17,tuning.damage(17,true));assertEquals(17,tuning.damage(17,false));
        assertEquals(102,tuning.cooldown(102,true));assertEquals(102,tuning.cooldown(102,false));
    }
    @Test void sidesCanBeTunedIndependently(){
        var tuning=new CombatTuning(.75,1.5,1.25,.8,25,16);
        assertEquals(15,tuning.damage(20,true));assertEquals(30,tuning.damage(20,false));
        assertEquals(125,tuning.cooldown(100,true));assertEquals(80,tuning.cooldown(100,false));
    }
    @Test void authoredEnemySwiftAndCadenceStayBounded(){
        var tuning=CombatTuning.defaults();
        assertEquals(25,tuning.swift(Integer.MAX_VALUE,true));assertEquals(0,tuning.swift(-10,true));
        assertEquals(16,tuning.actionGap(Integer.MAX_VALUE,true));assertEquals(20,tuning.actionGap(0,true));
        assertEquals(8,tuning.actionGap(200,false));assertEquals(200,tuning.swift(200,false));
    }
    @Test void minimumEnemyGapAppliesWithoutAnAffix(){
        assertEquals(40,new CombatTuning(1,1,1,1,25,40).actionGap(0,true));
    }
    @Test void cooldownCannotCollapseToZero(){
        assertEquals(1,CombatTuning.defaults().cooldown(0,true));
        assertEquals(1,new CombatTuning(1,1,.25,.25,25,16).cooldown(1,false));
    }
    @Test void veryLongCooldownsCannotWrapTheActionClock(){
        assertTrue(CombatTuning.defaults().cooldown(Double.MAX_VALUE,true)<=Long.MAX_VALUE/4d);
        assertThrows(IllegalArgumentException.class,()->CombatTuning.defaults().cooldown(Double.NaN,true));
        assertThrows(IllegalArgumentException.class,()->CombatTuning.defaults().cooldown(-1,true));
    }
    @Test void invalidSideSettingsAreRejectedBeforeStartup(){
        for(double value:new double[]{Double.NaN,Double.POSITIVE_INFINITY,-1,11}){
            assertThrows(IllegalArgumentException.class,()->new CombatTuning(value,1,1,1,25,16));
            assertThrows(IllegalArgumentException.class,()->new CombatTuning(1,value,1,1,25,16));
        }
        for(double value:new double[]{Double.NaN,Double.POSITIVE_INFINITY,0,.1,5}){
            assertThrows(IllegalArgumentException.class,()->new CombatTuning(1,1,value,1,25,16));
            assertThrows(IllegalArgumentException.class,()->new CombatTuning(1,1,1,value,25,16));
        }
        assertThrows(IllegalArgumentException.class,()->new CombatTuning(1,1,1,1,-1,16));
        assertThrows(IllegalArgumentException.class,()->new CombatTuning(1,1,1,1,201,16));
        assertThrows(IllegalArgumentException.class,()->new CombatTuning(1,1,1,1,25,7));
        assertThrows(IllegalArgumentException.class,()->new CombatTuning(1,1,1,1,25,201));
    }
    @Test void configValidationRejectsNonfiniteCombatValues(){
        var config=new RunConfig();config.partnerDamageMultiplier=Double.NaN;
        assertThrows(IllegalArgumentException.class,config::validate);
        config.partnerDamageMultiplier=1;config.combatDamageMultiplier=Double.POSITIVE_INFINITY;
        assertThrows(IllegalArgumentException.class,config::validate);
        config.combatDamageMultiplier=1;config.moveCooldownBaseSeconds=-1;
        assertThrows(IllegalArgumentException.class,config::validate);
    }
}
