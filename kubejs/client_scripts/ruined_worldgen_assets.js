// Infinite Domain: inert ruined workstation visual assets, based on the installed Minecraft 1.21.1 model contract.
// The Last Days destroy_stage_5 is fully opaque; do not use mining overlays as permanent geometry.
// Preserve native face UVs and shapes. Register in kubejs namespace, matching the block registry.
// All models intentionally inherit the currently selected resource pack; legacy infinite_domain aliases remain available.
const RUINED_VISUAL_CONTRACT = {
    "ruined_furnace": {
        "parent": "minecraft:block/furnace",
        "blockstate": {
            "variants": {
                "facing=east": {
                    "model": "kubejs:block/ruined_furnace",
                    "y": 90
                },
                "facing=north": {
                    "model": "kubejs:block/ruined_furnace"
                },
                "facing=south": {
                    "model": "kubejs:block/ruined_furnace",
                    "y": 180
                },
                "facing=west": {
                    "model": "kubejs:block/ruined_furnace",
                    "y": 270
                }
            }
        }
    },
    "ruined_smoker": {
        "parent": "minecraft:block/smoker",
        "blockstate": {
            "variants": {
                "facing=east": {
                    "model": "kubejs:block/ruined_smoker",
                    "y": 90
                },
                "facing=north": {
                    "model": "kubejs:block/ruined_smoker"
                },
                "facing=south": {
                    "model": "kubejs:block/ruined_smoker",
                    "y": 180
                },
                "facing=west": {
                    "model": "kubejs:block/ruined_smoker",
                    "y": 270
                }
            }
        }
    },
    "ruined_blast_furnace": {
        "parent": "minecraft:block/blast_furnace",
        "blockstate": {
            "variants": {
                "facing=east": {
                    "model": "kubejs:block/ruined_blast_furnace",
                    "y": 90
                },
                "facing=north": {
                    "model": "kubejs:block/ruined_blast_furnace"
                },
                "facing=south": {
                    "model": "kubejs:block/ruined_blast_furnace",
                    "y": 180
                },
                "facing=west": {
                    "model": "kubejs:block/ruined_blast_furnace",
                    "y": 270
                }
            }
        }
    },
    "ruined_stonecutter": {
        "parent": "minecraft:block/stonecutter",
        "blockstate": {
            "variants": {
                "facing=east": {
                    "model": "kubejs:block/ruined_stonecutter",
                    "y": 90
                },
                "facing=north": {
                    "model": "kubejs:block/ruined_stonecutter"
                },
                "facing=south": {
                    "model": "kubejs:block/ruined_stonecutter",
                    "y": 180
                },
                "facing=west": {
                    "model": "kubejs:block/ruined_stonecutter",
                    "y": 270
                }
            }
        }
    },
    "ruined_smithing_table": {
        "parent": "minecraft:block/smithing_table",
        "blockstate": {
            "variants": {
                "": {
                    "model": "kubejs:block/ruined_smithing_table"
                }
            }
        }
    },
    "ruined_grindstone": {
        "parent": "minecraft:block/grindstone",
        "blockstate": {
            "variants": {
                "face=ceiling,facing=east": {
                    "model": "kubejs:block/ruined_grindstone",
                    "x": 180,
                    "y": 270
                },
                "face=ceiling,facing=north": {
                    "model": "kubejs:block/ruined_grindstone",
                    "x": 180,
                    "y": 180
                },
                "face=ceiling,facing=south": {
                    "model": "kubejs:block/ruined_grindstone",
                    "x": 180
                },
                "face=ceiling,facing=west": {
                    "model": "kubejs:block/ruined_grindstone",
                    "x": 180,
                    "y": 90
                },
                "face=floor,facing=east": {
                    "model": "kubejs:block/ruined_grindstone",
                    "y": 90
                },
                "face=floor,facing=north": {
                    "model": "kubejs:block/ruined_grindstone"
                },
                "face=floor,facing=south": {
                    "model": "kubejs:block/ruined_grindstone",
                    "y": 180
                },
                "face=floor,facing=west": {
                    "model": "kubejs:block/ruined_grindstone",
                    "y": 270
                },
                "face=wall,facing=east": {
                    "model": "kubejs:block/ruined_grindstone",
                    "x": 90,
                    "y": 90
                },
                "face=wall,facing=north": {
                    "model": "kubejs:block/ruined_grindstone",
                    "x": 90
                },
                "face=wall,facing=south": {
                    "model": "kubejs:block/ruined_grindstone",
                    "x": 90,
                    "y": 180
                },
                "face=wall,facing=west": {
                    "model": "kubejs:block/ruined_grindstone",
                    "x": 90,
                    "y": 270
                }
            }
        }
    },
    "ruined_cartography_table": {
        "parent": "minecraft:block/cartography_table",
        "blockstate": {
            "variants": {
                "": {
                    "model": "kubejs:block/ruined_cartography_table"
                }
            }
        }
    },
    "ruined_fletching_table": {
        "parent": "minecraft:block/fletching_table",
        "blockstate": {
            "variants": {
                "": {
                    "model": "kubejs:block/ruined_fletching_table"
                }
            }
        }
    },
    "ruined_loom": {
        "parent": "minecraft:block/loom",
        "blockstate": {
            "variants": {
                "facing=east": {
                    "model": "kubejs:block/ruined_loom",
                    "y": 90
                },
                "facing=north": {
                    "model": "kubejs:block/ruined_loom"
                },
                "facing=south": {
                    "model": "kubejs:block/ruined_loom",
                    "y": 180
                },
                "facing=west": {
                    "model": "kubejs:block/ruined_loom",
                    "y": 270
                }
            }
        }
    },
    "ruined_lectern": {
        "parent": "minecraft:block/lectern",
        "blockstate": {
            "variants": {
                "facing=east": {
                    "model": "kubejs:block/ruined_lectern",
                    "y": 90
                },
                "facing=north": {
                    "model": "kubejs:block/ruined_lectern"
                },
                "facing=south": {
                    "model": "kubejs:block/ruined_lectern",
                    "y": 180
                },
                "facing=west": {
                    "model": "kubejs:block/ruined_lectern",
                    "y": 270
                }
            }
        }
    },
    "ruined_brewing_stand": {
        "parent": "minecraft:block/brewing_stand",
        "blockstate": {
            "multipart": [
                {
                    "apply": {
                        "model": "kubejs:block/ruined_brewing_stand"
                    }
                },
                {
                    "apply": {
                        "model": "minecraft:block/brewing_stand_empty0"
                    }
                },
                {
                    "apply": {
                        "model": "minecraft:block/brewing_stand_empty1"
                    }
                },
                {
                    "apply": {
                        "model": "minecraft:block/brewing_stand_empty2"
                    }
                }
            ]
        }
    },
    "ruined_composter": {
        "parent": "minecraft:block/composter",
        "blockstate": {
            "variants": {
                "": {
                    "model": "kubejs:block/ruined_composter"
                }
            }
        }
    },
    "ruined_cauldron": {
        "parent": "minecraft:block/cauldron",
        "blockstate": {
            "variants": {
                "": {
                    "model": "kubejs:block/ruined_cauldron"
                }
            }
        }
    },
    "ruined_crafting_table": {
        "parent": "minecraft:block/crafting_table",
        "blockstate": {
            "variants": {
                "": {
                    "model": "kubejs:block/ruined_crafting_table"
                }
            }
        }
    },
    "ruined_anvil": {
        "parent": "minecraft:block/damaged_anvil",
        "blockstate": {
            "variants": {
                "facing=east": {
                    "model": "kubejs:block/ruined_anvil",
                    "y": 270
                },
                "facing=north": {
                    "model": "kubejs:block/ruined_anvil",
                    "y": 180
                },
                "facing=south": {
                    "model": "kubejs:block/ruined_anvil"
                },
                "facing=west": {
                    "model": "kubejs:block/ruined_anvil",
                    "y": 90
                }
            }
        }
    },
    "ruined_campfire": {
        "parent": "minecraft:block/campfire_off",
        "blockstate": {
            "variants": {
                "facing=east": {
                    "model": "kubejs:block/ruined_campfire",
                    "y": 270
                },
                "facing=north": {
                    "model": "kubejs:block/ruined_campfire",
                    "y": 180
                },
                "facing=south": {
                    "model": "kubejs:block/ruined_campfire"
                },
                "facing=west": {
                    "model": "kubejs:block/ruined_campfire",
                    "y": 90
                }
            }
        }
    },
    "ruined_soul_campfire": {
        "parent": "minecraft:block/campfire_off",
        "blockstate": {
            "variants": {
                "facing=east": {
                    "model": "kubejs:block/ruined_soul_campfire",
                    "y": 270
                },
                "facing=north": {
                    "model": "kubejs:block/ruined_soul_campfire",
                    "y": 180
                },
                "facing=south": {
                    "model": "kubejs:block/ruined_soul_campfire"
                },
                "facing=west": {
                    "model": "kubejs:block/ruined_soul_campfire",
                    "y": 90
                }
            }
        }
    },
    "ruined_enchanting_table": {
        "parent": "minecraft:block/enchanting_table",
        "blockstate": {
            "variants": {
                "": {
                    "model": "kubejs:block/ruined_enchanting_table"
                }
            }
        }
    }
}

ClientEvents.generateAssets('last', event => {
    Object.keys(RUINED_VISUAL_CONTRACT).forEach(id => {
        const def = RUINED_VISUAL_CONTRACT[id]
        event.json(`kubejs:blockstates/${id}.json`, def.blockstate)
        event.json(`kubejs:models/block/${id}.json`, { parent: def.parent })
        event.json(`kubejs:models/item/${id}.json`, { parent: `kubejs:block/${id}` })
    })
})
