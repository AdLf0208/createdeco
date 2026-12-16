//! Pure slice-1 rules for Create Deco: the vanilla-material support recipes
//! and the parent-surface refusal table. No game types here — the content
//! recipes in `data/createdeco/recipe/` carry these exact shapes, and the
//! unit tests pin them so the JSON and the rule cannot drift apart.

/// A landed support metal: its vanilla ingredient and its output block id.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Metal {
    Iron,
    Copper,
}

impl Metal {
    /// The plain vanilla item the jar recipe names (no tag, no Create item).
    #[must_use]
    pub const fn ingredient(self) -> &'static str {
        match self {
            Metal::Iron => "minecraft:iron_ingot",
            Metal::Copper => "minecraft:copper_ingot",
        }
    }

    /// The block the recipe produces, in this port's namespace.
    #[must_use]
    pub const fn output(self) -> &'static str {
        match self {
            Metal::Iron => "createdeco:iron_support",
            Metal::Copper => "createdeco:copper_support",
        }
    }
}

/// The result of one successful craft, with the exact counts the in-game
/// leg asserts: what came out, and how many ingredients the grid consumed.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CraftOutcome {
    pub output: &'static str,
    pub count: u32,
    pub consumed: u32,
}

/// Why a craft was refused. Every variant names the slot or surface it hit,
/// so a refusal is a precise sentence, not a silent empty grid.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CraftError {
    MissingIngredient {
        slot: usize,
    },
    WrongIngredient {
        slot: usize,
        found: &'static str,
    },
    UnexpectedItem {
        slot: usize,
        found: &'static str,
    },
    ParentBound {
        recipe: &'static str,
        surface: &'static str,
    },
    UnknownRecipe {
        recipe: &'static str,
    },
}

impl core::fmt::Display for CraftError {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        match self {
            CraftError::MissingIngredient { slot } => {
                write!(f, "missing ingredient at grid slot {slot}")
            }
            CraftError::WrongIngredient { slot, found } => {
                write!(f, "wrong ingredient {found} at grid slot {slot}")
            }
            CraftError::UnexpectedItem { slot, found } => {
                write!(f, "unexpected item {found} at grid slot {slot}")
            }
            CraftError::ParentBound { recipe, surface } => {
                write!(f, "{recipe} blocked(parent-surface: {surface})")
            }
            CraftError::UnknownRecipe { recipe } => write!(f, "unknown recipe {recipe}"),
        }
    }
}

impl std::error::Error for CraftError {}

/// The 3x3 cells of the jar's hollow-plus pattern, row-major:
/// `" b " / "b b" / " b "` — the four edge-midpoint cells, centre empty.
pub const PLUS_CELLS: [usize; 4] = [1, 3, 5, 7];

/// The `create_reborn:` surface a parent-bound recipe needs, or `None` when
/// the recipe is landed in slice 1. Upstream names `create:` items; our
/// parent port is `create_reborn` and has landed none of them yet (slice 1:
/// creative_motor, shaft, cogwheel only), so each entry is a precise block.
#[must_use]
pub fn parent_bound_surface(recipe: &str) -> Option<&'static str> {
    match recipe {
        "zinc_support" => Some("create_reborn:zinc_ingot"),
        "brass_support" => Some("create_reborn:brass_ingot"),
        "andesite_support" => Some("create_reborn:andesite_alloy"),
        "industrial_iron_support" => Some("create_reborn:industrial_iron_block"),
        _ => None,
    }
}

/// Crafts one landed support from a 3x3 grid (row-major `Option`s). The five
/// plus cells must hold the metal's vanilla ingredient and every other cell
/// must be empty — exactly the jar shape, so an extra item anywhere refuses.
pub fn craft(metal: Metal, grid: &[Option<&'static str>; 9]) -> Result<CraftOutcome, CraftError> {
    let want = metal.ingredient(); // four cells, four ingots consumed
    for (slot, &found) in grid.iter().enumerate() {
        if PLUS_CELLS.contains(&slot) {
            match found {
                None => return Err(CraftError::MissingIngredient { slot }),
                Some(item) if item == want => {}
                Some(item) => {
                    return Err(CraftError::WrongIngredient { slot, found: item });
                }
            }
        } else if let Some(item) = found {
            return Err(CraftError::UnexpectedItem { slot, found: item });
        }
    }
    Ok(CraftOutcome {
        output: metal.output(),
        count: 4,
        consumed: 4,
    })
}

/// Crafts by upstream recipe id. Landed ids craft; parent-bound ids refuse
/// naming their missing `create_reborn:` surface; anything else refuses by
/// name. Recipe ids are the caller's `&'static str` table keys.
pub fn craft_by_id(
    recipe: &'static str,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    match recipe {
        "iron_support" => craft(Metal::Iron, grid),
        "copper_support" => craft(Metal::Copper, grid),
        _ => match parent_bound_surface(recipe) {
            Some(surface) => Err(CraftError::ParentBound { recipe, surface }),
            None => Err(CraftError::UnknownRecipe { recipe }),
        },
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn plus_grid(ingredient: &str) -> [Option<&str>; 9] {
        // Jar pattern " b " / "b b" / " b " in a 3x3 grid (row-major):
        // cells 1, 3, 5, 7 hold the ingredient; the centre (4) and the
        // corners stay empty — four ingots in, four supports out.
        let mut grid: [Option<&str>; 9] = [None; 9];
        for slot in [1usize, 3, 5, 7] {
            grid[slot] = Some(ingredient);
        }
        grid
    }

    #[test]
    fn iron_support_crafts_four_from_four_iron_ingots_in_the_plus_pattern() {
        let got = craft_by_id("iron_support", &plus_grid("minecraft:iron_ingot"))
            .expect("exact jar grid must craft");
        assert_eq!(got.output, "createdeco:iron_support");
        assert_eq!(got.count, 4);
        assert_eq!(got.consumed, 4);
    }

    #[test]
    fn copper_support_crafts_four_from_four_copper_ingots() {
        let got = craft_by_id("copper_support", &plus_grid("minecraft:copper_ingot"))
            .expect("exact jar grid must craft");
        assert_eq!(got.output, "createdeco:copper_support");
        assert_eq!(got.count, 4);
        assert_eq!(got.consumed, 4);
    }

    #[test]
    fn a_filled_corner_refuses_the_craft() {
        let mut grid = plus_grid("minecraft:iron_ingot");
        grid[0] = Some("minecraft:iron_ingot");
        let err = craft_by_id("iron_support", &grid).expect_err("corner must refuse");
        assert!(
            matches!(err, CraftError::UnexpectedItem { slot: 0, .. }),
            "expected UnexpectedItem at slot 0, got {err:?}"
        );
    }

    #[test]
    fn the_wrong_metal_refuses_the_craft() {
        let err = craft_by_id("iron_support", &plus_grid("minecraft:copper_ingot"))
            .expect_err("copper in the iron recipe must refuse");
        assert!(
            matches!(err, CraftError::WrongIngredient { slot: 1, .. }),
            "expected WrongIngredient at slot 1, got {err:?}"
        );
    }

    #[test]
    fn a_missing_arm_refuses_the_craft() {
        let mut grid = plus_grid("minecraft:copper_ingot");
        grid[5] = None;
        let err = craft_by_id("copper_support", &grid).expect_err("missing arm must refuse");
        assert!(
            matches!(err, CraftError::MissingIngredient { slot: 5 }),
            "expected MissingIngredient at slot 5, got {err:?}"
        );
    }

    #[test]
    fn a_filled_centre_refuses_the_craft() {
        // The jar pattern has an empty centre ("b b"); a fifth ingot there
        // is an unexpected item, exactly as in game.
        let mut grid = plus_grid("minecraft:iron_ingot");
        grid[4] = Some("minecraft:iron_ingot");
        let err = craft_by_id("iron_support", &grid).expect_err("filled centre must refuse");
        assert!(
            matches!(err, CraftError::UnexpectedItem { slot: 4, .. }),
            "expected UnexpectedItem at slot 4, got {err:?}"
        );
    }

    #[test]
    fn zinc_support_is_refused_naming_the_missing_create_reborn_surface() {
        // Upstream zinc_support takes create:zinc_ingot. Our parent port is
        // create_reborn and has landed no zinc ingot, so the craft is refused
        // by name — never silently re-pointed at a vanilla or other-mod item.
        let err = craft_by_id("zinc_support", &plus_grid("create_reborn:zinc_ingot"))
            .expect_err("parent-bound recipe must refuse");
        assert_eq!(
            err,
            CraftError::ParentBound {
                recipe: "zinc_support",
                surface: "create_reborn:zinc_ingot",
            }
        );
        assert_eq!(
            parent_bound_surface("zinc_support"),
            Some("create_reborn:zinc_ingot")
        );
        assert_eq!(
            parent_bound_surface("brass_support"),
            Some("create_reborn:brass_ingot")
        );
        assert_eq!(
            parent_bound_surface("andesite_support"),
            Some("create_reborn:andesite_alloy")
        );
        assert_eq!(
            parent_bound_surface("industrial_iron_support"),
            Some("create_reborn:industrial_iron_block")
        );
        assert_eq!(parent_bound_surface("iron_support"), None);
    }

    #[test]
    fn an_unknown_recipe_id_is_refused_by_name() {
        let err = craft_by_id("nope_support", &plus_grid("minecraft:iron_ingot"))
            .expect_err("unknown id must refuse");
        assert_eq!(
            err,
            CraftError::UnknownRecipe {
                recipe: "nope_support"
            }
        );
    }
}
