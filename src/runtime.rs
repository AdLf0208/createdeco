//! Pure rules for Create Deco: the vanilla-material support recipes, the
//! red-brick stonecutting variants and the parent-surface refusal table. No
//! game types here — the content recipes in `data/createdeco/recipe/` carry
//! these exact shapes, and the unit tests pin them so the JSON and the rule
//! cannot drift apart.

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
    WrongShape {
        offered: &'static str,
        asked: &'static str,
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
            CraftError::WrongShape { offered, asked } => {
                write!(f, "cannot cut {asked} from {offered}")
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
        "iron_sheet_metal" => Some("create_reborn:iron_sheet"),
        _ => None,
    }
}

/// A red-brick building variant the jar cuts from a full vanilla brick block
/// at a stonecutter: one input block in, one decorative block out.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum RedBrick {
    Corner,
    Long,
    Short,
    Tiled,
}

impl RedBrick {
    /// Every carried variant, in the jar's recipe-name order.
    pub const ALL: [Self; 4] = [Self::Corner, Self::Long, Self::Short, Self::Tiled];

    /// Its position in [`RedBrick::ALL`].
    #[must_use]
    pub const fn index(self) -> usize {
        match self {
            RedBrick::Corner => 0,
            RedBrick::Long => 1,
            RedBrick::Short => 2,
            RedBrick::Tiled => 3,
        }
    }

    /// The block-id stem this variant registers under (`corner_red_bricks`).
    #[must_use]
    pub const fn stem(self) -> &'static str {
        match self {
            RedBrick::Corner => "corner_red_bricks",
            RedBrick::Long => "long_red_bricks",
            RedBrick::Short => "short_red_bricks",
            RedBrick::Tiled => "tiled_red_bricks",
        }
    }

    /// The upstream recipe file stem this variant is cut by.
    #[must_use]
    pub const fn recipe(self) -> &'static str {
        match self {
            RedBrick::Corner => "corner_red_bricks_from_bricks_stonecutting",
            RedBrick::Long => "long_red_bricks_from_bricks_stonecutting",
            RedBrick::Short => "short_red_bricks_from_bricks_stonecutting",
            RedBrick::Tiled => "tiled_red_bricks_from_bricks_stonecutting",
        }
    }

    /// The block this variant registers, in this port's namespace.
    #[must_use]
    pub const fn output(self) -> &'static str {
        match self {
            RedBrick::Corner => "createdeco:corner_red_bricks",
            RedBrick::Long => "createdeco:long_red_bricks",
            RedBrick::Short => "createdeco:short_red_bricks",
            RedBrick::Tiled => "createdeco:tiled_red_bricks",
        }
    }
}

/// The one full-block input every carried base red-brick stonecutting recipe
/// takes.
pub const RED_BRICK_INPUT: &str = "minecraft:bricks";

/// A red-brick building shape: the form independent of the brick pattern.
/// The jar ships all three for every red-brick variant, and a stonecutter
/// cuts a full brick block into two slabs but only one stairs or wall.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Shape {
    Slab,
    Stairs,
    Wall,
}

impl Shape {
    /// Every carried shape.
    pub const ALL: [Self; 3] = [Self::Slab, Self::Stairs, Self::Wall];

    /// Its position in [`Shape::ALL`].
    #[must_use]
    pub const fn index(self) -> usize {
        match self {
            Shape::Slab => 0,
            Shape::Stairs => 1,
            Shape::Wall => 2,
        }
    }

    /// The block-id suffix this shape registers under.
    #[must_use]
    pub const fn suffix(self) -> &'static str {
        match self {
            Shape::Slab => "slab",
            Shape::Stairs => "stairs",
            Shape::Wall => "wall",
        }
    }

    /// How many items one full brick block cuts into for this shape: a block
    /// is two slabs, but one stairs or one wall.
    #[must_use]
    pub const fn count(self) -> u32 {
        match self {
            Shape::Slab => 2,
            Shape::Stairs | Shape::Wall => 1,
        }
    }

    /// The cracked-brick block this shape registers under.
    #[must_use]
    pub const fn cracked_output(self) -> &'static str {
        match self {
            Shape::Slab => "createdeco:cracked_red_brick_slab",
            Shape::Stairs => "createdeco:cracked_red_brick_stairs",
            Shape::Wall => "createdeco:cracked_red_brick_wall",
        }
    }

    /// The jar's recipe stem for cutting this shape from cracked bricks
    /// (`cracked_red_brick_slab`).
    #[must_use]
    pub const fn cracked_stem(self) -> &'static str {
        match self {
            Shape::Slab => "cracked_red_brick_slab",
            Shape::Stairs => "cracked_red_brick_stairs",
            Shape::Wall => "cracked_red_brick_wall",
        }
    }

    /// The mossy-brick block this shape registers under.
    #[must_use]
    pub const fn mossy_output(self) -> &'static str {
        match self {
            Shape::Slab => "createdeco:mossy_red_brick_slab",
            Shape::Stairs => "createdeco:mossy_red_brick_stairs",
            Shape::Wall => "createdeco:mossy_red_brick_wall",
        }
    }

    /// The jar's recipe stem for the mossy shape (`mossy_red_brick_slab`).
    #[must_use]
    pub const fn mossy_stem(self) -> &'static str {
        match self {
            Shape::Slab => "mossy_red_brick_slab",
            Shape::Stairs => "mossy_red_brick_stairs",
            Shape::Wall => "mossy_red_brick_wall",
        }
    }

    /// The jar's shaped-crafting pattern for this shape, row-major over the
    /// 3x3 grid: `true` where a full brick block goes (`XXX` slab, the
    /// staircase stairs, two rows of three wall).
    #[must_use]
    pub const fn craft_pattern(self) -> [bool; 9] {
        match self {
            // XXX
            Shape::Slab => [true, true, true, false, false, false, false, false, false],
            // X..
            // XX.
            // XXX
            Shape::Stairs => [true, false, false, true, true, false, true, true, true],
            // XXX
            // XXX
            Shape::Wall => [true, true, true, true, true, true, false, false, false],
        }
    }

    /// The pattern's bounding box as (rows, columns).
    const fn craft_bounds(self) -> (usize, usize) {
        match self {
            Shape::Slab => (1, 3),
            Shape::Stairs => (3, 3),
            Shape::Wall => (2, 3),
        }
    }

    /// How many shape blocks one shaped craft yields (the jar's counts).
    #[must_use]
    pub const fn craft_count(self) -> u32 {
        match self {
            Shape::Slab => 6,
            Shape::Stairs => 4,
            Shape::Wall => 6,
        }
    }

    /// How many full brick blocks the pattern consumes.
    #[must_use]
    pub const fn craft_consumed(self) -> u32 {
        match self {
            Shape::Slab => 3,
            Shape::Stairs | Shape::Wall => 6,
        }
    }
}

/// One carried derived block: a brick pattern in one building shape.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct BrickShape {
    pub variant: RedBrick,
    pub shape: Shape,
}

impl BrickShape {
    /// Every carried derived block, variant-major then shape, the order
    /// [`BrickShape::index`] counts in.
    pub const ALL: [Self; 12] = [
        Self::new(RedBrick::Corner, Shape::Slab),
        Self::new(RedBrick::Corner, Shape::Stairs),
        Self::new(RedBrick::Corner, Shape::Wall),
        Self::new(RedBrick::Long, Shape::Slab),
        Self::new(RedBrick::Long, Shape::Stairs),
        Self::new(RedBrick::Long, Shape::Wall),
        Self::new(RedBrick::Short, Shape::Slab),
        Self::new(RedBrick::Short, Shape::Stairs),
        Self::new(RedBrick::Short, Shape::Wall),
        Self::new(RedBrick::Tiled, Shape::Slab),
        Self::new(RedBrick::Tiled, Shape::Stairs),
        Self::new(RedBrick::Tiled, Shape::Wall),
    ];

    /// One derived block: a brick pattern in a building shape.
    #[must_use]
    pub const fn new(variant: RedBrick, shape: Shape) -> Self {
        Self { variant, shape }
    }

    /// Its position in [`BrickShape::ALL`].
    #[must_use]
    pub const fn index(self) -> usize {
        self.variant.index() * Shape::ALL.len() + self.shape.index()
    }

    /// The block this shape registers, in this port's namespace.
    #[must_use]
    pub const fn output(self) -> &'static str {
        match (self.variant, self.shape) {
            (RedBrick::Corner, Shape::Slab) => "createdeco:corner_red_brick_slab",
            (RedBrick::Corner, Shape::Stairs) => "createdeco:corner_red_brick_stairs",
            (RedBrick::Corner, Shape::Wall) => "createdeco:corner_red_brick_wall",
            (RedBrick::Long, Shape::Slab) => "createdeco:long_red_brick_slab",
            (RedBrick::Long, Shape::Stairs) => "createdeco:long_red_brick_stairs",
            (RedBrick::Long, Shape::Wall) => "createdeco:long_red_brick_wall",
            (RedBrick::Short, Shape::Slab) => "createdeco:short_red_brick_slab",
            (RedBrick::Short, Shape::Stairs) => "createdeco:short_red_brick_stairs",
            (RedBrick::Short, Shape::Wall) => "createdeco:short_red_brick_wall",
            (RedBrick::Tiled, Shape::Slab) => "createdeco:tiled_red_brick_slab",
            (RedBrick::Tiled, Shape::Stairs) => "createdeco:tiled_red_brick_stairs",
            (RedBrick::Tiled, Shape::Wall) => "createdeco:tiled_red_brick_wall",
        }
    }

    /// The recipe-name stem the jar uses for this block (`corner_red_brick_slab`).
    #[must_use]
    pub const fn stem(self) -> &'static str {
        match (self.variant, self.shape) {
            (RedBrick::Corner, Shape::Slab) => "corner_red_brick_slab",
            (RedBrick::Corner, Shape::Stairs) => "corner_red_brick_stairs",
            (RedBrick::Corner, Shape::Wall) => "corner_red_brick_wall",
            (RedBrick::Long, Shape::Slab) => "long_red_brick_slab",
            (RedBrick::Long, Shape::Stairs) => "long_red_brick_stairs",
            (RedBrick::Long, Shape::Wall) => "long_red_brick_wall",
            (RedBrick::Short, Shape::Slab) => "short_red_brick_slab",
            (RedBrick::Short, Shape::Stairs) => "short_red_brick_stairs",
            (RedBrick::Short, Shape::Wall) => "short_red_brick_wall",
            (RedBrick::Tiled, Shape::Slab) => "tiled_red_brick_slab",
            (RedBrick::Tiled, Shape::Stairs) => "tiled_red_brick_stairs",
            (RedBrick::Tiled, Shape::Wall) => "tiled_red_brick_wall",
        }
    }
}

/// A carried stonecutter input in the red-brick set: a full brick block cuts
/// every shape, and an already-derived block cuts only its own shape.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CutSource {
    /// The vanilla brick block the base variants are cut from.
    VanillaBricks,
    /// One carried full brick block (corner/long/short/tiled).
    Base(RedBrick),
    /// One carried derived block (a slab, stairs or wall).
    Shape(BrickShape),
}

impl CutSource {
    /// The input block id this source names.
    #[must_use]
    pub fn id(self) -> &'static str {
        match self {
            CutSource::VanillaBricks => RED_BRICK_INPUT,
            CutSource::Base(variant) => variant.output(),
            CutSource::Shape(shape) => shape.output(),
        }
    }

    /// The recipe-name stem the jar uses for this input.
    #[must_use]
    pub fn stem(self) -> &'static str {
        match self {
            CutSource::VanillaBricks => "bricks",
            CutSource::Base(variant) => variant.stem(),
            CutSource::Shape(shape) => shape.stem(),
        }
    }
}

/// Cuts one carried derived shape from a carried source. A full block yields
/// the shape's own count; a shape only re-cuts to a sibling of its own kind,
/// one for one, and never to itself (the jar ships no self recipe).
pub fn cut(source: CutSource, output: BrickShape) -> Result<CraftOutcome, CraftError> {
    let count = match source {
        CutSource::Shape(from) => {
            if from.shape != output.shape {
                return Err(CraftError::WrongShape {
                    offered: from.shape.suffix(),
                    asked: output.shape.suffix(),
                });
            }
            if from == output {
                return Err(CraftError::UnknownRecipe {
                    recipe: output.stem(),
                });
            }
            1
        }
        CutSource::Base(_) | CutSource::VanillaBricks => output.shape.count(),
    };
    Ok(CraftOutcome {
        output: output.output(),
        count,
        consumed: 1,
    })
}

/// The jar's recipe id for cutting `output` from `source`, e.g.
/// `corner_red_brick_slab_from_long_red_bricks_stonecutting`.
#[must_use]
pub fn recipe_id(output: BrickShape, source: CutSource) -> String {
    format!("{}_from_{}_stonecutting", output.stem(), source.stem())
}

/// Cuts one red-brick variant from a stonecutter input. Only the vanilla brick
/// block is carried, so every other input refuses naming what was offered
/// (the in-game control with `minecraft:stone` asserts exactly that refusal).
pub fn stonecut(input: &'static str, variant: RedBrick) -> Result<CraftOutcome, CraftError> {
    if input != RED_BRICK_INPUT {
        return Err(CraftError::WrongIngredient {
            slot: 600,
            found: input,
        });
    }
    Ok(CraftOutcome {
        output: variant.output(),
        count: 1,
        consumed: 1,
    })
}

/// A cooking station the jar ships cracked-brick recipes for.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CookKind {
    /// The furnace (`minecraft:smelting`, 200 ticks).
    Smelting,
    /// The blast furnace (`minecraft:blasting`, 100 ticks).
    Blasting,
}

impl CookKind {
    /// Every carried cooking kind.
    pub const ALL: [Self; 2] = [Self::Smelting, Self::Blasting];

    /// The jar recipe-file suffix this kind is named by.
    #[must_use]
    pub const fn recipe_suffix(self) -> &'static str {
        match self {
            CookKind::Smelting => "smelting",
            CookKind::Blasting => "blasting",
        }
    }

    /// How many ticks the station takes for one cook.
    #[must_use]
    pub const fn ticks(self) -> u32 {
        match self {
            CookKind::Smelting => 200,
            CookKind::Blasting => 100,
        }
    }
}

/// The one carried cooking input: the vanilla bricks block.
pub const COOK_INPUT: &str = "minecraft:bricks";

/// The block both carried cooking recipes produce.
pub const CRACKED_RED_BRICKS: &str = "createdeco:cracked_red_bricks";

/// The result of one cooking operation, with the cook time the station takes.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CookOutcome {
    pub output: &'static str,
    pub count: u32,
    pub consumed: u32,
    pub ticks: u32,
}

/// Cooks one carried input at the named station. Only the vanilla bricks
/// block is carried, so every other input refuses naming slot 300 (the
/// furnace menu's input slot in Horizon's container ids).
pub fn cook(input: &'static str, kind: CookKind) -> Result<CookOutcome, CraftError> {
    if input != COOK_INPUT {
        return Err(CraftError::WrongIngredient {
            slot: 300,
            found: input,
        });
    }
    Ok(CookOutcome {
        output: CRACKED_RED_BRICKS,
        count: 1,
        consumed: 1,
        ticks: kind.ticks(),
    })
}

/// The jar's recipe id for the carried cook at `kind`, e.g.
/// `cracked_red_bricks_from_bricks_smelting`.
#[must_use]
pub fn cook_recipe_id(kind: CookKind) -> String {
    format!("cracked_red_bricks_from_bricks_{}", kind.recipe_suffix())
}

/// Cuts one shape from the carried cracked red bricks block: a full block is
/// two slabs but one stairs or one wall. Only that block is carried, so any
/// other input refuses naming slot 600 (the stonecutter's input slot).
pub fn cut_cracked(input: &'static str, shape: Shape) -> Result<CraftOutcome, CraftError> {
    if input != CRACKED_RED_BRICKS {
        return Err(CraftError::WrongIngredient {
            slot: 600,
            found: input,
        });
    }
    Ok(CraftOutcome {
        output: shape.cracked_output(),
        count: shape.count(),
        consumed: 1,
    })
}

/// The jar's recipe id for cutting `shape` from the cracked red bricks block,
/// e.g. `cracked_red_brick_slab_from_cracked_red_bricks_stonecutting`.
#[must_use]
pub fn cracked_recipe_id(shape: Shape) -> String {
    let stem = shape.cracked_stem();
    format!("{stem}_from_cracked_red_bricks_stonecutting")
}

/// Cuts one mossy shape from the carried mossy red bricks block at a
/// stonecutter: a full block is two slabs but one stairs or one wall. Only
/// that block is carried, so any other input refuses naming slot 600.
pub fn cut_mossy(input: &'static str, shape: Shape) -> Result<CraftOutcome, CraftError> {
    if input != MOSSY_OUTPUT {
        return Err(CraftError::WrongIngredient {
            slot: 600,
            found: input,
        });
    }
    Ok(CraftOutcome {
        output: shape.mossy_output(),
        count: shape.count(),
        consumed: 1,
    })
}

/// The jar's recipe id for cutting `shape` from the mossy red bricks block,
/// e.g. `mossy_red_brick_slab_from_mossy_red_bricks_stonecutting`.
#[must_use]
pub fn mossy_recipe_id(shape: Shape) -> String {
    let stem = shape.mossy_stem();
    format!("{stem}_from_mossy_red_bricks_stonecutting")
}

/// A cracked-brick shaped recipe the jar ships at a crafting table: three
/// bricks in a row make six slabs, six bricks in the staircase make four
/// stairs, and two rows of three make six walls.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CrackedCraft {
    Slab,
    Stairs,
    Wall,
}

impl CrackedCraft {
    /// Every carried shaped recipe.
    pub const ALL: [Self; 3] = [Self::Slab, Self::Stairs, Self::Wall];

    /// The shape this craft makes.
    #[must_use]
    pub const fn shape(self) -> Shape {
        match self {
            CrackedCraft::Slab => Shape::Slab,
            CrackedCraft::Stairs => Shape::Stairs,
            CrackedCraft::Wall => Shape::Wall,
        }
    }

    /// The jar pattern, row-major over the 3x3 grid: `true` where a cracked
    /// brick goes. A shaped recipe matches at any offset, so a slab is the same
    /// recipe in any row (the in-game leg places it in the bottom one).
    #[must_use]
    pub const fn pattern(self) -> [bool; 9] {
        self.shape().craft_pattern()
    }

    /// The pattern's bounding box as (rows, columns).
    const fn bounds(self) -> (usize, usize) {
        self.shape().craft_bounds()
    }

    /// How many shape blocks one craft yields (the jar's counts).
    #[must_use]
    pub const fn count(self) -> u32 {
        self.shape().craft_count()
    }

    /// How many cracked bricks the pattern consumes.
    #[must_use]
    pub const fn consumed(self) -> u32 {
        self.shape().craft_consumed()
    }

    /// The jar recipe-file stem (`cracked_red_brick_slab`).
    #[must_use]
    pub const fn recipe(self) -> &'static str {
        self.shape().cracked_stem()
    }
}

/// The bounding box of a grid's non-empty cells as
/// (top row, left column, bottom row, right column).
fn occupied_bounds(grid: &[Option<&'static str>; 9]) -> Option<(usize, usize, usize, usize)> {
    let mut bounds: Option<(usize, usize, usize, usize)> = None;
    for (slot, cell) in grid.iter().enumerate() {
        if cell.is_none() {
            continue;
        }
        let (row, col) = (slot / 3, slot % 3);
        bounds = Some(match bounds {
            None => (row, col, row, col),
            Some((top, left, bottom, right)) => {
                (top.min(row), left.min(col), bottom.max(row), right.max(col))
            }
        });
    }
    bounds
}

/// Crafts one shaped recipe from a 3x3 grid exactly as shaped matching works:
/// the pattern may sit at any offset, every cell it covers must hold
/// `ingredient` and every other cell must be empty.
fn craft_pattern_grid(
    pattern: [bool; 9],
    (rows, cols): (usize, usize),
    ingredient: &'static str,
    output: &'static str,
    count: u32,
    consumed: u32,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    let Some((top, left, _, _)) = occupied_bounds(grid) else {
        let slot = pattern.iter().position(|&on| on).unwrap_or(0);
        return Err(CraftError::MissingIngredient { slot });
    };
    let mut missing = None;
    let mut wrong = None;
    let mut extra = None;
    for (slot, cell) in grid.iter().copied().enumerate() {
        let (row, col) = (slot / 3, slot % 3);
        let in_pattern = row >= top
            && row < top + rows
            && col >= left
            && col < left + cols
            && pattern[(row - top) * cols + (col - left)];
        match (in_pattern, cell) {
            (true, None) => missing = missing.or(Some(slot)),
            (true, Some(item)) if item != ingredient => {
                wrong = wrong.or(Some((slot, item)));
            }
            (true, Some(_)) => {}
            (false, Some(item)) => extra = extra.or(Some((slot, item))),
            (false, None) => {}
        }
    }
    if let Some((slot, found)) = wrong {
        return Err(CraftError::WrongIngredient { slot, found });
    }
    if let Some(slot) = missing {
        return Err(CraftError::MissingIngredient { slot });
    }
    if let Some((slot, found)) = extra {
        return Err(CraftError::UnexpectedItem { slot, found });
    }
    Ok(CraftOutcome {
        output,
        count,
        consumed,
    })
}

/// Crafts one cracked-brick shape from a 3x3 grid exactly as the shaped recipe
/// matches it: the pattern may sit at any offset, every cell it covers must
/// hold a cracked brick and every other cell must be empty.
pub fn craft_cracked(
    craft: CrackedCraft,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    craft_pattern_grid(
        craft.pattern(),
        craft.bounds(),
        CRACKED_RED_BRICKS,
        craft.shape().cracked_output(),
        craft.count(),
        craft.consumed(),
        grid,
    )
}

/// Crafts one derived shape from its own full red-brick block at a crafting
/// table: three bricks in a row make six slabs, the six-brick staircase four
/// stairs, two rows of three six walls. Shaped matching is offset-independent;
/// any other item in a pattern cell refuses, and anything outside the pattern
/// is an unexpected item.
pub fn craft_brick_block(
    variant: RedBrick,
    shape: Shape,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    craft_pattern_grid(
        shape.craft_pattern(),
        shape.craft_bounds(),
        variant.output(),
        BrickShape::new(variant, shape).output(),
        shape.craft_count(),
        shape.craft_consumed(),
        grid,
    )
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

/// A carried locked door: a vanilla door re-keyed with one redstone torch.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum DoorLock {
    /// The copper door, the only jar sibling whose door is vanilla.
    Copper,
}

impl DoorLock {
    /// Every carried locked door.
    pub const ALL: [Self; 1] = [Self::Copper];

    /// The vanilla door the recipe takes.
    #[must_use]
    pub const fn door(self) -> &'static str {
        match self {
            DoorLock::Copper => "minecraft:copper_door",
        }
    }

    /// The redstone torch the recipe takes.
    #[must_use]
    pub const fn torch(self) -> &'static str {
        match self {
            DoorLock::Copper => "minecraft:redstone_torch",
        }
    }

    /// The block this recipe produces, in this port's namespace.
    #[must_use]
    pub const fn output(self) -> &'static str {
        match self {
            DoorLock::Copper => "createdeco:locked_copper_door",
        }
    }

    /// The jar recipe-file stem (`locked_copper_door`).
    #[must_use]
    pub const fn recipe(self) -> &'static str {
        match self {
            DoorLock::Copper => "locked_copper_door",
        }
    }
}

/// Locks one carried door: exactly its vanilla door and one redstone torch in
/// any two grid cells, nothing else. One door plus one torch makes one locked
/// door and consumes both.
pub fn lock_door(
    lock: DoorLock,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    let (mut door, mut torch, mut first_empty) = (None, None, None);
    for (slot, cell) in grid.iter().copied().enumerate() {
        let Some(item) = cell else {
            first_empty.get_or_insert(slot);
            continue;
        };
        if item == lock.door() {
            if door.is_some() {
                return Err(CraftError::UnexpectedItem { slot, found: item });
            }
            door = Some(slot);
        } else if item == lock.torch() {
            if torch.is_some() {
                return Err(CraftError::UnexpectedItem { slot, found: item });
            }
            torch = Some(slot);
        } else {
            return Err(CraftError::WrongIngredient { slot, found: item });
        }
    }
    if door.is_none() || torch.is_none() {
        return Err(CraftError::MissingIngredient {
            slot: first_empty.unwrap_or(0),
        });
    }
    Ok(CraftOutcome {
        output: lock.output(),
        count: 1,
        consumed: 2,
    })
}

/// The one netherite ingot the jar's nugget recipe takes.
pub const NETHERITE_INGOT: &str = "minecraft:netherite_ingot";

/// The nugget item that recipe produces, in this port's namespace.
pub const NETHERITE_NUGGET: &str = "createdeco:netherite_nugget";

/// A shapeless crafting recipe the jar ships: one ingredient anywhere in the
/// grid, a fixed result. Shapeless matching ignores position, so the in-game
/// cell is only one witness of "any cell".
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ShapelessCraft {
    /// One netherite ingot breaks into nine netherite nuggets.
    NetheriteNugget,
}

impl ShapelessCraft {
    /// Every carried shapeless recipe.
    pub const ALL: [Self; 1] = [Self::NetheriteNugget];

    /// The one ingredient the grid must hold.
    #[must_use]
    pub const fn ingredient(self) -> &'static str {
        match self {
            ShapelessCraft::NetheriteNugget => NETHERITE_INGOT,
        }
    }

    /// The item the recipe produces.
    #[must_use]
    pub const fn output(self) -> &'static str {
        match self {
            ShapelessCraft::NetheriteNugget => NETHERITE_NUGGET,
        }
    }

    /// How many items one craft yields.
    #[must_use]
    pub const fn count(self) -> u32 {
        match self {
            ShapelessCraft::NetheriteNugget => 9,
        }
    }

    /// The jar recipe-file stem (`netherite_nugget_from_netherite_ingot`).
    #[must_use]
    pub const fn recipe(self) -> &'static str {
        match self {
            ShapelessCraft::NetheriteNugget => "netherite_nugget_from_netherite_ingot",
        }
    }
}

/// Crafts a carried shapeless recipe: exactly the listed ingredient, once,
/// anywhere in the grid, and nothing else. Extra items refuse naming the
/// first extra cell, a wrong single item names its own, an empty grid misses.
pub fn craft_shapeless(
    craft: ShapelessCraft,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    let want = craft.ingredient();
    let mut cells = grid
        .iter()
        .copied()
        .enumerate()
        .filter_map(|(slot, cell)| cell.map(|item| (slot, item)));
    let Some((slot, item)) = cells.next() else {
        return Err(CraftError::MissingIngredient { slot: 0 });
    };
    if item != want {
        return Err(CraftError::WrongIngredient { slot, found: item });
    }
    if let Some((slot, found)) = cells.next() {
        return Err(CraftError::UnexpectedItem { slot, found });
    }
    Ok(CraftOutcome {
        output: craft.output(),
        count: craft.count(),
        consumed: 1,
    })
}

/// A shaped recipe that packs netherite nuggets back into an ingot: the jar
/// ships one, the full 3x3 grid of a single symbol.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum NuggetCraft {
    /// `netherite_ingot`: nine nuggets -> one `minecraft:netherite_ingot`.
    Ingot,
}

impl NuggetCraft {
    /// Every carried shaped nugget recipe.
    pub const ALL: [Self; 1] = [Self::Ingot];

    /// The jar pattern, row-major: the full grid of one symbol.
    #[must_use]
    pub const fn pattern(self) -> [bool; 9] {
        [true; 9]
    }

    /// The one ingredient the pattern holds.
    #[must_use]
    pub const fn ingredient(self) -> &'static str {
        match self {
            NuggetCraft::Ingot => NETHERITE_NUGGET,
        }
    }

    /// The item the recipe produces.
    #[must_use]
    pub const fn output(self) -> &'static str {
        match self {
            NuggetCraft::Ingot => NETHERITE_INGOT,
        }
    }

    /// How many items one craft yields.
    #[must_use]
    pub const fn count(self) -> u32 {
        match self {
            NuggetCraft::Ingot => 1,
        }
    }

    /// How many nuggets the pattern consumes.
    #[must_use]
    pub const fn consumed(self) -> u32 {
        match self {
            NuggetCraft::Ingot => 9,
        }
    }

    /// The jar recipe-file stem (`netherite_ingot`).
    #[must_use]
    pub const fn recipe(self) -> &'static str {
        match self {
            NuggetCraft::Ingot => "netherite_ingot",
        }
    }
}

/// Crafts the jar's nugget-to-ingot recipe: the full 3x3 grid of netherite
/// nuggets packs into one netherite ingot. Any other item in a pattern cell
/// refuses naming that cell, a hole names its missing cell.
pub fn craft_nuggets(
    craft: NuggetCraft,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    craft_pattern_grid(
        craft.pattern(),
        (3, 3),
        craft.ingredient(),
        craft.output(),
        craft.count(),
        craft.consumed(),
        grid,
    )
}

/// A metal the jar ships a coin pile for: a coin item and the layered
/// coinstack block it presses into. All seven piles are carried; the jar's
/// pressing recipes that make the coins need Create's mechanical press, which
/// the `create_reborn` parent has not landed ([`COIN_PRESS_SURFACE`]), so only
/// the self-contained round trip is carried for every metal.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CoinMetal {
    Copper,
    Gold,
    Netherite,
    Iron,
    Zinc,
    Brass,
    IndustrialIron,
}

impl CoinMetal {
    /// Every carried coin metal.
    pub const ALL: [Self; 7] = [
        Self::Copper,
        Self::Gold,
        Self::Netherite,
        Self::Iron,
        Self::Zinc,
        Self::Brass,
        Self::IndustrialIron,
    ];

    /// The id stem both of its items share (`netherite`).
    #[must_use]
    pub const fn stem(self) -> &'static str {
        match self {
            CoinMetal::Copper => "copper",
            CoinMetal::Gold => "gold",
            CoinMetal::Netherite => "netherite",
            CoinMetal::Iron => "iron",
            CoinMetal::Zinc => "zinc",
            CoinMetal::Brass => "brass",
            CoinMetal::IndustrialIron => "industrial_iron",
        }
    }

    /// The coin item, in this port's namespace.
    #[must_use]
    pub const fn coin(self) -> &'static str {
        match self {
            CoinMetal::Copper => "createdeco:copper_coin",
            CoinMetal::Gold => "createdeco:gold_coin",
            CoinMetal::Netherite => "createdeco:netherite_coin",
            CoinMetal::Iron => "createdeco:iron_coin",
            CoinMetal::Zinc => "createdeco:zinc_coin",
            CoinMetal::Brass => "createdeco:brass_coin",
            CoinMetal::IndustrialIron => "createdeco:industrial_iron_coin",
        }
    }

    /// The coinstack block (and its item), in this port's namespace.
    #[must_use]
    pub const fn coinstack(self) -> &'static str {
        match self {
            CoinMetal::Copper => "createdeco:copper_coinstack",
            CoinMetal::Gold => "createdeco:gold_coinstack",
            CoinMetal::Netherite => "createdeco:netherite_coinstack",
            CoinMetal::Iron => "createdeco:iron_coinstack",
            CoinMetal::Zinc => "createdeco:zinc_coinstack",
            CoinMetal::Brass => "createdeco:brass_coinstack",
            CoinMetal::IndustrialIron => "createdeco:industrial_iron_coinstack",
        }
    }
}

/// The `create:pressing` machine the jar presses every coin in. Our parent port
/// is `create_reborn`, which has landed no mechanical press, so every coin's
/// real source stays `blocked(parent-surface: create_reborn:mechanical_press)`
/// and only the round trip is carried.
pub const COIN_PRESS_SURFACE: &str = "create_reborn:mechanical_press";

/// How many coins one coinstack layer is worth: the jar's loot table entries
/// count four per layer, so a full stack of eight layers drops 32.
pub const COINS_PER_LAYER: u32 = 4;

/// The most layers a coinstack holds: the jar's blockstate is layers=1..8.
pub const MAX_COINSTACK_LAYERS: u8 = 8;

/// What one broken coinstack drops: its coin item and how many.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CoinstackLoot {
    pub coin: &'static str,
    pub count: u32,
}

/// The loot one broken coinstack drops at `layers`, or `None` outside 1..=8
/// where the jar's loot table has no matching entry (nothing would drop).
#[must_use]
pub fn coinstack_loot(metal: CoinMetal, layers: u8) -> Option<CoinstackLoot> {
    if layers == 0 || layers > MAX_COINSTACK_LAYERS {
        return None;
    }
    Some(CoinstackLoot {
        coin: metal.coin(),
        count: u32::from(layers) * COINS_PER_LAYER,
    })
}

/// Presses four coins of one metal into one coinstack (the jar's shapeless
/// recipe): exactly four of that metal's coins in the grid and nothing else.
/// A foreign item refuses at its cell, too few coins name the first empty
/// cell, a fifth coin is an unexpected item.
pub fn craft_coinstack(
    metal: CoinMetal,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    let mut coins = 0u32;
    let mut extra = None;
    for (slot, cell) in grid.iter().copied().enumerate() {
        let Some(item) = cell else { continue };
        if item != metal.coin() {
            return Err(CraftError::WrongIngredient { slot, found: item });
        }
        coins += 1;
        if coins > COINS_PER_LAYER {
            extra.get_or_insert(slot);
        }
    }
    if coins < COINS_PER_LAYER {
        let slot = grid.iter().position(Option::is_none).unwrap_or(0);
        return Err(CraftError::MissingIngredient { slot });
    }
    if let Some(slot) = extra {
        return Err(CraftError::UnexpectedItem {
            slot,
            found: metal.coin(),
        });
    }
    Ok(CraftOutcome {
        output: metal.coinstack(),
        count: 1,
        consumed: COINS_PER_LAYER,
    })
}

/// Unpacks one coinstack into four coins (the jar's reverse shapeless recipe):
/// exactly one coinstack of that metal in the grid. Any other item refuses at
/// its cell, a second coinstack is unexpected, an empty grid misses.
pub fn unstack_coins(
    metal: CoinMetal,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    let mut found = None;
    for (slot, cell) in grid.iter().copied().enumerate() {
        let Some(item) = cell else { continue };
        if item != metal.coinstack() {
            return Err(CraftError::WrongIngredient { slot, found: item });
        }
        if found.is_some() {
            return Err(CraftError::UnexpectedItem { slot, found: item });
        }
        found = Some(slot);
    }
    if found.is_none() {
        return Err(CraftError::MissingIngredient { slot: 0 });
    }
    Ok(CraftOutcome {
        output: metal.coin(),
        count: COINS_PER_LAYER,
        consumed: 1,
    })
}

/// A window metal whose jar recipe binds a vanilla ingot through the common
/// `c:ingots/<metal>` tag: three ingots around one colorless glass.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum WindowMetal {
    Iron,
    Copper,
}

impl WindowMetal {
    /// Every carried window.
    pub const ALL: [Self; 2] = [Self::Iron, Self::Copper];

    /// The id stem (`iron`, `copper`).
    #[must_use]
    pub const fn stem(self) -> &'static str {
        match self {
            WindowMetal::Iron => "iron",
            WindowMetal::Copper => "copper",
        }
    }

    /// The common item tag the jar recipe names for the three ingots.
    #[must_use]
    pub const fn ingot_tag(self) -> &'static str {
        match self {
            WindowMetal::Iron => "c:ingots/iron",
            WindowMetal::Copper => "c:ingots/copper",
        }
    }

    /// The vanilla item this port's tag file declares for that tag (no
    /// engine-level common tags exist at this pin; the port ships them).
    #[must_use]
    pub const fn ingot(self) -> &'static str {
        match self {
            WindowMetal::Iron => "minecraft:iron_ingot",
            WindowMetal::Copper => "minecraft:copper_ingot",
        }
    }

    /// The window block the recipe produces.
    #[must_use]
    pub const fn output(self) -> &'static str {
        match self {
            WindowMetal::Iron => "createdeco:iron_window",
            WindowMetal::Copper => "createdeco:copper_window",
        }
    }

    /// The jar recipe-file stem (`iron_window`).
    #[must_use]
    pub const fn recipe(self) -> &'static str {
        match self {
            WindowMetal::Iron => "iron_window",
            WindowMetal::Copper => "copper_window",
        }
    }
}

/// The item tag the jar window recipes name for the glass centre.
pub const WINDOW_GLASS_TAG: &str = "c:glass_blocks/colorless";

/// The vanilla glass this port's tag file declares for that tag.
pub const WINDOW_GLASS: &str = "minecraft:glass";

/// The three cells holding the metal ingots (the jar pattern `" # " / "#X#"`).
pub const WINDOW_INGOT_CELLS: [usize; 3] = [1, 3, 5];

/// The centre cell holding the glass.
pub const WINDOW_GLASS_CELL: usize = 4;

/// How many windows one craft yields (the jar's result count).
pub const WINDOW_COUNT: u32 = 2;

/// How many items the pattern consumes (three ingots plus one glass).
pub const WINDOW_CONSUMED: u32 = 4;

/// Crafts one window from the jar's `" # " / "#X#"` pattern: three ingots of
/// the metal (top middle, middle left, middle right) and one colorless glass in
/// the centre, every other cell empty. The ingot and glass tags this port declares resolve
/// to exactly the ids the rule names (see `WindowMetal::ingot` and
/// `WINDOW_GLASS`), so the rule and the shipped data cannot drift apart.
pub fn craft_window(
    metal: WindowMetal,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    let ingot = metal.ingot();
    for (slot, &found) in grid.iter().enumerate() {
        let want = if WINDOW_INGOT_CELLS.contains(&slot) {
            ingot
        } else if slot == WINDOW_GLASS_CELL {
            WINDOW_GLASS
        } else {
            if let Some(item) = found {
                return Err(CraftError::UnexpectedItem { slot, found: item });
            }
            continue;
        };
        match found {
            None => return Err(CraftError::MissingIngredient { slot }),
            Some(item) if item == want => {}
            Some(item) => return Err(CraftError::WrongIngredient { slot, found: item }),
        }
    }
    Ok(CraftOutcome {
        output: metal.output(),
        count: WINDOW_COUNT,
        consumed: WINDOW_CONSUMED,
    })
}

/// The cells of the jar's two-row pane pattern (`"###" / "###"`), row-major:
/// six windows fill the top two rows.
pub const WINDOW_PANE_CELLS: [usize; 6] = [0, 1, 2, 3, 4, 5];

/// How many panes one craft yields (the jar's result count).
pub const WINDOW_PANE_COUNT: u32 = 16;

/// How many windows the pattern consumes.
pub const WINDOW_PANE_CONSUMED: u32 = 6;

/// The jar's pane pattern, row-major over the 3x3 grid.
const PANE_PATTERN: [bool; 9] = [true, true, true, true, true, true, false, false, false];

impl WindowMetal {
    /// The pane block the jar's pane recipe produces, in this port's namespace.
    #[must_use]
    pub const fn pane(self) -> &'static str {
        match self {
            WindowMetal::Iron => "createdeco:iron_window_pane",
            WindowMetal::Copper => "createdeco:copper_window_pane",
        }
    }

    /// The jar recipe-file stem for the pane (`iron_window_pane`).
    #[must_use]
    pub const fn pane_recipe(self) -> &'static str {
        match self {
            WindowMetal::Iron => "iron_window_pane",
            WindowMetal::Copper => "copper_window_pane",
        }
    }
}

/// Crafts one window pane from six windows in the jar's two-row pattern: the
/// pattern may sit at any offset, every cell it covers must hold that metal's
/// window and every other cell must be empty. Six windows make sixteen panes.
pub fn craft_window_pane(
    metal: WindowMetal,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    craft_pattern_grid(
        PANE_PATTERN,
        (2, 3),
        metal.output(),
        metal.pane(),
        WINDOW_PANE_COUNT,
        WINDOW_PANE_CONSUMED,
        grid,
    )
}

/// One horizontal side of a pane, east/north/south/west as the state prints them.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PaneSide {
    East,
    North,
    South,
    West,
}

impl PaneSide {
    /// The four horizontal sides, in the order vanilla prints the properties.
    pub const ALL: [Self; 4] = [Self::East, Self::North, Self::South, Self::West];

    /// The property name in the block state (`east`, `north`, `south`, `west`).
    #[must_use]
    pub const fn name(self) -> &'static str {
        match self {
            Self::East => "east",
            Self::North => "north",
            Self::South => "south",
            Self::West => "west",
        }
    }
}

/// One horizontal neighbour of a pane as the attach rule sees it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PaneNeighbour {
    /// Another pane of the same iron-bars shape family: always connects.
    Pane,
    /// A full sturdy face (a solid block): connects.
    Sturdy,
    /// Anything else (air, a non-solid shape): never connects.
    Other,
}

impl PaneNeighbour {
    /// Whether a pane connects to this neighbour.
    #[must_use]
    pub const fn attaches(self) -> bool {
        matches!(self, Self::Pane | Self::Sturdy)
    }
}

/// The four horizontal connection properties of a carried pane block.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct PaneConnections {
    pub east: bool,
    pub north: bool,
    pub south: bool,
    pub west: bool,
}

impl PaneConnections {
    /// The connections of a pane with the given horizontal neighbours, by side;
    /// a side named twice is still one connection and unnamed sides stay open.
    #[must_use]
    pub fn from_neighbours(neighbours: &[(PaneSide, PaneNeighbour)]) -> Self {
        let mut connections = Self::default();
        for &(side, neighbour) in neighbours {
            if !neighbour.attaches() {
                continue;
            }
            match side {
                PaneSide::East => connections.east = true,
                PaneSide::North => connections.north = true,
                PaneSide::South => connections.south = true,
                PaneSide::West => connections.west = true,
            }
        }
        connections
    }

    /// Whether the pane connects on `side`.
    #[must_use]
    pub const fn connects(self, side: PaneSide) -> bool {
        match side {
            PaneSide::East => self.east,
            PaneSide::North => self.north,
            PaneSide::South => self.south,
            PaneSide::West => self.west,
        }
    }

    /// The exact state suffix vanilla prints for a dry pane, properties in its
    /// alphabetical order (`[east=…,north=…,south=…,waterlogged=false,west=…]`).
    #[must_use]
    pub fn state(self) -> String {
        format!(
            "[east={},north={},south={},waterlogged=false,west={}]",
            self.east, self.north, self.south, self.west
        )
    }
}

/// A metal block the jar cuts from a vanilla ingot at a stonecutter: the
/// iron/copper catwalk set (walkways, stairs, railings), mesh fences, bars and
/// bars overlays, the copper bars, the iron ladder and the support wedges.
/// Every member takes `minecraft:{iron,copper}_ingot`, so none binds a
/// create_reborn item; the jar's shaped siblings over `c:plates/*` stay out.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum MetalLeftover {
    CopperBars,
    CopperBarsOverlay,
    CopperCatwalk,
    CopperCatwalkRailing,
    CopperCatwalkStairs,
    CopperMeshFence,
    CopperSupportWedge,
    IronBarsOverlay,
    IronCatwalk,
    IronCatwalkRailing,
    IronCatwalkStairs,
    IronLadder,
    IronMeshFence,
    IronSupportWedge,
}

impl MetalLeftover {
    /// Every carried leftover, in the jar census order.
    pub const ALL: [Self; 14] = [
        Self::CopperBars,
        Self::CopperBarsOverlay,
        Self::CopperCatwalk,
        Self::CopperCatwalkRailing,
        Self::CopperCatwalkStairs,
        Self::CopperMeshFence,
        Self::CopperSupportWedge,
        Self::IronBarsOverlay,
        Self::IronCatwalk,
        Self::IronCatwalkRailing,
        Self::IronCatwalkStairs,
        Self::IronLadder,
        Self::IronMeshFence,
        Self::IronSupportWedge,
    ];

    /// The block-id stem (`copper_catwalk`).
    #[must_use]
    pub const fn stem(self) -> &'static str {
        match self {
            Self::CopperBars => "copper_bars",
            Self::CopperBarsOverlay => "copper_bars_overlay",
            Self::CopperCatwalk => "copper_catwalk",
            Self::CopperCatwalkRailing => "copper_catwalk_railing",
            Self::CopperCatwalkStairs => "copper_catwalk_stairs",
            Self::CopperMeshFence => "copper_mesh_fence",
            Self::CopperSupportWedge => "copper_support_wedge",
            Self::IronBarsOverlay => "iron_bars_overlay",
            Self::IronCatwalk => "iron_catwalk",
            Self::IronCatwalkRailing => "iron_catwalk_railing",
            Self::IronCatwalkStairs => "iron_catwalk_stairs",
            Self::IronLadder => "iron_ladder",
            Self::IronMeshFence => "iron_mesh_fence",
            Self::IronSupportWedge => "iron_support_wedge",
        }
    }

    /// The vanilla ingot the jar stonecuts it from.
    #[must_use]
    pub const fn ingot(self) -> &'static str {
        match self {
            Self::CopperBars
            | Self::CopperBarsOverlay
            | Self::CopperCatwalk
            | Self::CopperCatwalkRailing
            | Self::CopperCatwalkStairs
            | Self::CopperMeshFence
            | Self::CopperSupportWedge => "minecraft:copper_ingot",
            Self::IronBarsOverlay
            | Self::IronCatwalk
            | Self::IronCatwalkRailing
            | Self::IronCatwalkStairs
            | Self::IronLadder
            | Self::IronMeshFence
            | Self::IronSupportWedge => "minecraft:iron_ingot",
        }
    }

    /// The block the recipe produces, in this port's namespace.
    #[must_use]
    pub const fn output(self) -> &'static str {
        match self {
            Self::CopperBars => "createdeco:copper_bars",
            Self::CopperBarsOverlay => "createdeco:copper_bars_overlay",
            Self::CopperCatwalk => "createdeco:copper_catwalk",
            Self::CopperCatwalkRailing => "createdeco:copper_catwalk_railing",
            Self::CopperCatwalkStairs => "createdeco:copper_catwalk_stairs",
            Self::CopperMeshFence => "createdeco:copper_mesh_fence",
            Self::CopperSupportWedge => "createdeco:copper_support_wedge",
            Self::IronBarsOverlay => "createdeco:iron_bars_overlay",
            Self::IronCatwalk => "createdeco:iron_catwalk",
            Self::IronCatwalkRailing => "createdeco:iron_catwalk_railing",
            Self::IronCatwalkStairs => "createdeco:iron_catwalk_stairs",
            Self::IronLadder => "createdeco:iron_ladder",
            Self::IronMeshFence => "createdeco:iron_mesh_fence",
            Self::IronSupportWedge => "createdeco:iron_support_wedge",
        }
    }

    /// How many blocks one ingot cuts into (the jar's result counts).
    #[must_use]
    pub const fn count(self) -> u32 {
        match self {
            Self::CopperCatwalkRailing | Self::IronCatwalkRailing => 8,
            Self::CopperCatwalkStairs | Self::IronCatwalkStairs | Self::IronLadder => 2,
            Self::CopperBars
            | Self::CopperBarsOverlay
            | Self::CopperCatwalk
            | Self::CopperMeshFence
            | Self::CopperSupportWedge
            | Self::IronBarsOverlay
            | Self::IronCatwalk
            | Self::IronMeshFence
            | Self::IronSupportWedge => 4,
        }
    }

    /// The jar recipe-file stem this block is cut by
    /// (`copper_catwalk_from_stonecutting`).
    #[must_use]
    pub const fn recipe(self) -> &'static str {
        match self {
            Self::CopperBars => "copper_bars_from_stonecutting",
            Self::CopperBarsOverlay => "copper_bars_overlay_from_stonecutting",
            Self::CopperCatwalk => "copper_catwalk_from_stonecutting",
            Self::CopperCatwalkRailing => "copper_catwalk_railing_from_stonecutting",
            Self::CopperCatwalkStairs => "copper_catwalk_stairs_from_stonecutting",
            Self::CopperMeshFence => "copper_mesh_fence_from_stonecutting",
            Self::CopperSupportWedge => "copper_support_wedge_from_stonecutting",
            Self::IronBarsOverlay => "iron_bars_overlay_from_stonecutting",
            Self::IronCatwalk => "iron_catwalk_from_stonecutting",
            Self::IronCatwalkRailing => "iron_catwalk_railing_from_stonecutting",
            Self::IronCatwalkStairs => "iron_catwalk_stairs_from_stonecutting",
            Self::IronLadder => "iron_ladder_from_stonecutting",
            Self::IronMeshFence => "iron_mesh_fence_from_stonecutting",
            Self::IronSupportWedge => "iron_support_wedge_from_stonecutting",
        }
    }
}

/// Cuts one metal leftover from its vanilla ingot at a stonecutter. Only the
/// two ingots are carried inputs, so any other input refuses naming slot 600
/// (the stonecutter's input slot), exactly as the red-brick cutter does.
pub fn cut_leftover(
    input: &'static str,
    leftover: MetalLeftover,
) -> Result<CraftOutcome, CraftError> {
    if input != leftover.ingot() {
        return Err(CraftError::WrongIngredient {
            slot: 600,
            found: input,
        });
    }
    Ok(CraftOutcome {
        output: leftover.output(),
        count: leftover.count(),
        consumed: 1,
    })
}

/// A landed hull metal: its storage-block tag and its hull block id. The jar
/// cuts every hull from `#c:storage_blocks/<metal>` at a stonecutter; its
/// shaped twin also needs `c:plates/<metal>`, which no provider ships.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum HullMetal {
    Iron,
    Copper,
}

impl HullMetal {
    /// Every carried hull.
    pub const ALL: [Self; 2] = [Self::Iron, Self::Copper];

    /// The id stem (`iron`).
    #[must_use]
    pub const fn stem(self) -> &'static str {
        match self {
            HullMetal::Iron => "iron",
            HullMetal::Copper => "copper",
        }
    }

    /// The common item tag the jar stonecutting recipe names.
    #[must_use]
    pub const fn storage_tag(self) -> &'static str {
        match self {
            HullMetal::Iron => "c:storage_blocks/iron",
            HullMetal::Copper => "c:storage_blocks/copper",
        }
    }

    /// The vanilla block this port's tag file declares for that tag (no
    /// engine-level common tags exist at this pin; the port ships them).
    #[must_use]
    pub const fn storage_block(self) -> &'static str {
        match self {
            HullMetal::Iron => "minecraft:iron_block",
            HullMetal::Copper => "minecraft:copper_block",
        }
    }

    /// The hull block the stonecutting recipe produces.
    #[must_use]
    pub const fn output(self) -> &'static str {
        match self {
            HullMetal::Iron => "createdeco:iron_hull",
            HullMetal::Copper => "createdeco:copper_hull",
        }
    }

    /// The jar recipe-file stem (`iron_hull_from_stonecutting`).
    #[must_use]
    pub const fn recipe(self) -> &'static str {
        match self {
            HullMetal::Iron => "iron_hull_from_stonecutting",
            HullMetal::Copper => "copper_hull_from_stonecutting",
        }
    }

    /// The plate tag the jar's shaped hull recipe still needs: no provider
    /// ships `c:plates/*`, so that recipe stays blocked and is not carried.
    #[must_use]
    pub const fn shaped_surface(self) -> &'static str {
        match self {
            HullMetal::Iron => "c:plates/iron",
            HullMetal::Copper => "c:plates/copper",
        }
    }
}

/// Cuts one hull from its metal storage block at a stonecutter. The tag this
/// port declares resolves to exactly [`HullMetal::storage_block`], so any
/// other input refuses naming slot 600 (the stonecutter's input slot).
pub fn cut_hull(input: &'static str, metal: HullMetal) -> Result<CraftOutcome, CraftError> {
    if input != metal.storage_block() {
        return Err(CraftError::WrongIngredient {
            slot: 600,
            found: input,
        });
    }
    Ok(CraftOutcome {
        output: metal.output(),
        count: 1,
        consumed: 1,
    })
}

/// A catwalk-stairs recipe the jar ships: two catwalks and one bars item in
/// the corner pattern `" c" / "cb"` make two stairs. The iron twin takes
/// vanilla iron bars; the copper twin takes the port's own copper bars (the
/// jar's exact ingredient), so the two recipes never share one bars item.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CatwalkStairs {
    Iron,
    Copper,
}

impl CatwalkStairs {
    /// Every carried catwalk-stairs recipe.
    pub const ALL: [Self; 2] = [Self::Iron, Self::Copper];

    /// The catwalk block the pattern holds twice.
    #[must_use]
    pub const fn catwalk(self) -> &'static str {
        match self {
            CatwalkStairs::Iron => "createdeco:iron_catwalk",
            CatwalkStairs::Copper => "createdeco:copper_catwalk",
        }
    }

    /// The bars item the pattern holds once.
    #[must_use]
    pub const fn bars(self) -> &'static str {
        match self {
            CatwalkStairs::Iron => "minecraft:iron_bars",
            CatwalkStairs::Copper => "createdeco:copper_bars",
        }
    }

    /// The stairs block the recipe produces.
    #[must_use]
    pub const fn output(self) -> &'static str {
        match self {
            CatwalkStairs::Iron => "createdeco:iron_catwalk_stairs",
            CatwalkStairs::Copper => "createdeco:copper_catwalk_stairs",
        }
    }

    /// How many stairs one craft yields (the jar's result count).
    #[must_use]
    pub const fn count(self) -> u32 {
        2
    }

    /// The jar recipe-file stem (`iron_catwalk_stairs`).
    #[must_use]
    pub const fn recipe(self) -> &'static str {
        match self {
            CatwalkStairs::Iron => "iron_catwalk_stairs",
            CatwalkStairs::Copper => "copper_catwalk_stairs",
        }
    }
}

/// Crafts the jar's catwalk-stairs recipe: the 2x2 corner pattern
/// `" c" / "cb"` anywhere in the grid - two catwalks and one bars item -
/// making two stairs and consuming all three. The pattern's empty corner must
/// stay empty: an item there is unexpected, a missing pattern cell names its
/// slot, a wrong item names its cell.
pub fn craft_catwalk_stairs(
    kind: CatwalkStairs,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    let pattern = [
        None,
        Some(kind.catwalk()),
        Some(kind.catwalk()),
        Some(kind.bars()),
    ];
    let Some((top, left, _, _)) = occupied_bounds(grid) else {
        return Err(CraftError::MissingIngredient { slot: 1 });
    };
    // Anchor on the occupied box like shaped matching does, but keep the 2x2
    // pattern inside the grid so every reported slot is a real cell.
    let (top, left) = (top.min(1), left.min(1));
    let mut missing = None;
    let mut wrong = None;
    let mut extra = None;
    for (slot, cell) in grid.iter().copied().enumerate() {
        let (row, col) = (slot / 3, slot % 3);
        let want = if row >= top && row < top + 2 && col >= left && col < left + 2 {
            pattern[(row - top) * 2 + (col - left)]
        } else {
            None
        };
        match (want, cell) {
            (Some(want), Some(found)) if want != found => wrong = wrong.or(Some((slot, found))),
            (Some(_), None) => missing = missing.or(Some(slot)),
            (None, Some(found)) => extra = extra.or(Some((slot, found))),
            _ => {}
        }
    }
    if let Some((slot, found)) = wrong {
        return Err(CraftError::WrongIngredient { slot, found });
    }
    if let Some(slot) = missing {
        return Err(CraftError::MissingIngredient { slot });
    }
    if let Some((slot, found)) = extra {
        return Err(CraftError::UnexpectedItem { slot, found });
    }
    Ok(CraftOutcome {
        output: kind.output(),
        count: kind.count(),
        consumed: 3,
    })
}

/// The block the jar's mossy recipes start from.
pub const MOSSY_BASE: &str = "minecraft:bricks";

/// The block the jar's mossy recipes produce.
pub const MOSSY_OUTPUT: &str = "createdeco:mossy_red_bricks";

/// A shapeless mossy-bricks recipe the jar ships: one bricks block plus one
/// moss source makes one mossy red bricks block.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum MossyCraft {
    /// `mossy_red_bricks_from_vine`.
    Vine,
    /// `mossy_red_bricks_from_moss_block`.
    MossBlock,
}

impl MossyCraft {
    /// Every carried mossy recipe.
    pub const ALL: [Self; 2] = [Self::Vine, Self::MossBlock];

    /// The moss item the grid must also hold.
    #[must_use]
    pub const fn ingredient(self) -> &'static str {
        match self {
            Self::Vine => "minecraft:vine",
            Self::MossBlock => "minecraft:moss_block",
        }
    }

    /// The id stem the jar recipe is named by (`vine`, `moss_block`).
    #[must_use]
    pub const fn stem(self) -> &'static str {
        match self {
            Self::Vine => "vine",
            Self::MossBlock => "moss_block",
        }
    }

    /// The jar recipe-file stem (`mossy_red_bricks_from_vine`).
    #[must_use]
    pub const fn recipe(self) -> &'static str {
        match self {
            Self::Vine => "mossy_red_bricks_from_vine",
            Self::MossBlock => "mossy_red_bricks_from_moss_block",
        }
    }
}

/// Crafts one mossy-bricks recipe: exactly one bricks block and one moss item
/// anywhere in the grid, and nothing else. One of each makes one mossy block
/// and consumes both. A second bricks or moss item is unexpected at its cell,
/// any other item is the wrong ingredient, and a missing one names the first
/// empty cell.
pub fn craft_mossy(
    craft: MossyCraft,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    let moss = craft.ingredient();
    let (mut base, mut mossed, mut first_empty) = (false, false, None);
    for (slot, cell) in grid.iter().copied().enumerate() {
        let Some(item) = cell else {
            first_empty.get_or_insert(slot);
            continue;
        };
        if item == MOSSY_BASE && !base {
            base = true;
        } else if item == moss && !mossed {
            mossed = true;
        } else if item == MOSSY_BASE || item == moss {
            return Err(CraftError::UnexpectedItem { slot, found: item });
        } else {
            return Err(CraftError::WrongIngredient { slot, found: item });
        }
    }
    if !base || !mossed {
        return Err(CraftError::MissingIngredient {
            slot: first_empty.unwrap_or(0),
        });
    }
    Ok(CraftOutcome {
        output: MOSSY_OUTPUT,
        count: 1,
        consumed: 2,
    })
}

/// Crafts one mossy shape from the carried mossy red bricks block at a
/// crafting table: three bricks in a row make six slabs, the six-brick
/// staircase four stairs, two rows of three six walls. Shaped matching is
/// offset-independent; any other item in a pattern cell refuses, and anything
/// outside the pattern is an unexpected item.
pub fn craft_mossy_block(
    shape: Shape,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    craft_pattern_grid(
        shape.craft_pattern(),
        shape.craft_bounds(),
        MOSSY_OUTPUT,
        shape.mossy_output(),
        shape.craft_count(),
        shape.craft_consumed(),
        grid,
    )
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

    fn pattern_grid(craft: CrackedCraft) -> [Option<&'static str>; 9] {
        shape_grid(craft.pattern(), CRACKED_RED_BRICKS)
    }

    fn shape_grid(pattern: [bool; 9], item: &'static str) -> [Option<&'static str>; 9] {
        let mut grid: [Option<&'static str>; 9] = [None; 9];
        for (slot, on) in pattern.iter().enumerate() {
            if *on {
                grid[slot] = Some(item);
            }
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

    #[test]
    fn bricks_cut_into_every_carried_red_brick_variant_one_for_one() {
        let want = [
            (RedBrick::Corner, "createdeco:corner_red_bricks"),
            (RedBrick::Long, "createdeco:long_red_bricks"),
            (RedBrick::Short, "createdeco:short_red_bricks"),
            (RedBrick::Tiled, "createdeco:tiled_red_bricks"),
        ];
        for (variant, output) in want {
            let got = stonecut(RED_BRICK_INPUT, variant).expect("bricks must cut");
            assert_eq!(got.output, output);
            assert_eq!(got.count, 1);
            assert_eq!(got.consumed, 1);
        }
        assert_eq!(RedBrick::ALL.len(), want.len());
    }

    #[test]
    fn stone_is_refused_by_the_red_brick_stonecutter_naming_the_input() {
        let err = stonecut("minecraft:stone", RedBrick::Corner).expect_err("stone is not carried");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 600,
                found: "minecraft:stone",
            }
        );
    }

    #[test]
    fn every_derived_shape_cuts_from_every_carried_base_brick() {
        for variant in RedBrick::ALL {
            for shape in BrickShape::ALL {
                let source = CutSource::Base(variant);
                let got = cut(source, shape).expect("a base must cut every shape");
                assert_eq!(got.output, shape.output());
                assert_eq!(got.consumed, 1);
                assert_eq!(got.count, shape.shape.count());
            }
        }
    }

    #[test]
    fn vanilla_bricks_cut_every_derived_shape() {
        for shape in BrickShape::ALL {
            let source = CutSource::VanillaBricks;
            let got = cut(source, shape).expect("bricks must cut every shape");
            assert_eq!(got.output, shape.output());
            assert_eq!(got.count, shape.shape.count());
        }
    }

    #[test]
    fn a_carried_shape_cuts_only_sibling_shapes_of_its_own_kind_one_for_one() {
        // ALL is variant-major then shape: [corner slab, stairs, wall], ...
        let source = CutSource::Shape(BrickShape::ALL[0]);
        let sibling = BrickShape::ALL[9];
        let wall = BrickShape::ALL[2];
        let got = cut(source, sibling).expect("a slab must cut a sibling slab");
        assert_eq!(got.output, "createdeco:tiled_red_brick_slab");
        assert_eq!(got.count, 1, "a slab source yields one slab");
        let err = cut(source, wall).expect_err("a slab cannot cut a wall");
        assert_eq!(err.to_string(), "cannot cut wall from slab");
        let err = cut(source, BrickShape::ALL[0]).expect_err("no self recipe");
        assert!(matches!(err, CraftError::UnknownRecipe { .. }));
    }

    #[test]
    fn derived_recipe_ids_match_the_jar_stems() {
        let corner_slab = BrickShape::ALL[0];
        let long_stairs = BrickShape::ALL[4];
        let short_wall = BrickShape::ALL[8];
        let tiled_wall = BrickShape::ALL[11];
        let found = recipe_id(corner_slab, CutSource::VanillaBricks);
        let want = "corner_red_brick_slab_from_bricks_stonecutting";
        assert_eq!(found, want);
        let found = recipe_id(long_stairs, CutSource::Base(RedBrick::Corner));
        let want = "long_red_brick_stairs_from_corner_red_bricks_stonecutting";
        assert_eq!(found, want);
        let found = recipe_id(tiled_wall, CutSource::Shape(short_wall));
        let want = "tiled_red_brick_wall_from_short_red_brick_wall_stonecutting";
        assert_eq!(found, want);
    }

    #[test]
    fn the_derived_shape_table_is_twelve_ordered_unique_blocks() {
        let expected = RedBrick::ALL.len() * Shape::ALL.len();
        assert_eq!(BrickShape::ALL.len(), expected);
        for (i, shape) in BrickShape::ALL.iter().enumerate() {
            assert_eq!(shape.index(), i, "ALL order must match index()");
            let earlier = &BrickShape::ALL[..i];
            let duplicate = earlier.iter().any(|other| other.output() == shape.output());
            assert!(!duplicate, "duplicate output at {i}: {shape:?}");
            assert!(shape.output().starts_with("createdeco:"));
        }
    }

    #[test]
    fn bricks_smelt_and_blast_into_one_cracked_red_bricks() {
        for kind in CookKind::ALL {
            let got = cook(COOK_INPUT, kind).expect("bricks must cook");
            assert_eq!(got.output, "createdeco:cracked_red_bricks");
            assert_eq!(got.count, 1);
            assert_eq!(got.consumed, 1);
            assert_eq!(got.ticks, kind.ticks());
            assert_eq!(
                cook_recipe_id(kind),
                format!("cracked_red_bricks_from_bricks_{}", kind.recipe_suffix())
            );
        }
        assert_eq!(CookKind::Smelting.ticks(), 200);
        assert_eq!(CookKind::Blasting.ticks(), 100);
    }

    #[test]
    fn the_furnaces_refuse_any_other_input_naming_slot_300() {
        for kind in CookKind::ALL {
            let err = cook("minecraft:stone", kind).expect_err("stone is not carried");
            assert_eq!(
                err,
                CraftError::WrongIngredient {
                    slot: 300,
                    found: "minecraft:stone",
                }
            );
        }
    }

    #[test]
    fn cracked_bricks_cut_into_their_three_shapes_with_the_jar_counts() {
        let want = [
            (Shape::Slab, "createdeco:cracked_red_brick_slab", 2),
            (Shape::Stairs, "createdeco:cracked_red_brick_stairs", 1),
            (Shape::Wall, "createdeco:cracked_red_brick_wall", 1),
        ];
        for (shape, output, count) in want {
            let got = cut_cracked(CRACKED_RED_BRICKS, shape).expect("cracked bricks must cut");
            assert_eq!(got.output, output);
            assert_eq!(got.count, count);
            assert_eq!(got.consumed, 1);
            assert_eq!(
                cracked_recipe_id(shape),
                format!(
                    "{}_from_cracked_red_bricks_stonecutting",
                    shape.cracked_stem()
                )
            );
        }
        assert_eq!(Shape::Slab.cracked_stem(), "cracked_red_brick_slab");
        assert_eq!(Shape::Stairs.cracked_stem(), "cracked_red_brick_stairs");
        assert_eq!(Shape::Wall.cracked_stem(), "cracked_red_brick_wall");
    }

    #[test]
    fn the_cracked_stonecutter_refuses_any_other_input_naming_slot_600() {
        for shape in Shape::ALL {
            let err = cut_cracked("minecraft:stone", shape).expect_err("stone is not carried");
            assert_eq!(
                err,
                CraftError::WrongIngredient {
                    slot: 600,
                    found: "minecraft:stone",
                }
            );
        }
    }

    #[test]
    fn cracked_brick_shaped_recipes_make_the_jar_counts() {
        let want = [
            (
                CrackedCraft::Slab,
                "createdeco:cracked_red_brick_slab",
                6,
                3,
            ),
            (
                CrackedCraft::Stairs,
                "createdeco:cracked_red_brick_stairs",
                4,
                6,
            ),
            (
                CrackedCraft::Wall,
                "createdeco:cracked_red_brick_wall",
                6,
                6,
            ),
        ];
        for (craft, output, count, consumed) in want {
            let grid = pattern_grid(craft);
            let got = craft_cracked(craft, &grid).expect("exact jar pattern must craft");
            assert_eq!(got.output, output, "{craft:?}");
            assert_eq!(got.count, count, "{craft:?}");
            assert_eq!(got.consumed, consumed, "{craft:?}");
            assert_eq!(craft.recipe(), output.trim_start_matches("createdeco:"));
        }
        // Shaped matching ignores the pattern's offset: a slab in the bottom
        // row (the brief's in-game grid) is the same recipe as the top row.
        let mut bottom = [None; 9];
        for slot in [6usize, 7, 8] {
            bottom[slot] = Some(CRACKED_RED_BRICKS);
        }
        let got = craft_cracked(CrackedCraft::Slab, &bottom).expect("bottom-row slab must craft");
        assert_eq!(got.output, "createdeco:cracked_red_brick_slab");
        assert_eq!(got.count, 6);
        assert_eq!(got.consumed, 3);
    }

    #[test]
    fn cracked_brick_shaped_recipes_refuse_other_items_and_unshaped_grids() {
        // Vanilla bricks in the same grid: the pattern is right, the item is not.
        let mut grid = pattern_grid(CrackedCraft::Slab);
        for slot in [0usize, 1, 2] {
            grid[slot] = Some("minecraft:bricks");
        }
        let err = craft_cracked(CrackedCraft::Slab, &grid).expect_err("vanilla bricks must refuse");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 0,
                found: "minecraft:bricks",
            }
        );

        // One extra brick outside the wall pattern is an unexpected item.
        let mut grid = pattern_grid(CrackedCraft::Wall);
        grid[6] = Some(CRACKED_RED_BRICKS);
        let err = craft_cracked(CrackedCraft::Wall, &grid).expect_err("extra brick must refuse");
        assert!(
            matches!(err, CraftError::UnexpectedItem { slot: 6, .. }),
            "expected UnexpectedItem at slot 6, got {err:?}"
        );

        // A hole in the stairs pattern names the missing cell.
        let mut grid = pattern_grid(CrackedCraft::Stairs);
        grid[4] = None;
        let err = craft_cracked(CrackedCraft::Stairs, &grid).expect_err("hole must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 4 });

        // An empty grid misses the first pattern cell.
        let empty: [Option<&'static str>; 9] = [None; 9];
        let err = craft_cracked(CrackedCraft::Slab, &empty).expect_err("empty grid must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 0 });
    }

    #[test]
    fn a_netherite_ingot_breaks_into_nine_nuggets_in_any_grid_cell() {
        for slot in 0..9 {
            let mut grid: [Option<&'static str>; 9] = [None; 9];
            grid[slot] = Some(NETHERITE_INGOT);
            let got = craft_shapeless(ShapelessCraft::NetheriteNugget, &grid)
                .expect("one ingot anywhere must craft");
            assert_eq!(got.output, "createdeco:netherite_nugget", "slot {slot}");
            assert_eq!(got.count, 9, "slot {slot}");
            assert_eq!(got.consumed, 1, "slot {slot}");
        }
        assert_eq!(ShapelessCraft::ALL, [ShapelessCraft::NetheriteNugget]);
        assert_eq!(
            ShapelessCraft::NetheriteNugget.recipe(),
            "netherite_nugget_from_netherite_ingot"
        );
    }

    #[test]
    fn the_netherite_nugget_recipe_refuses_scrap_extra_items_and_an_empty_grid() {
        // Netherite scrap is not the ingredient, wherever it sits.
        let mut grid: [Option<&'static str>; 9] = [None; 9];
        grid[4] = Some("minecraft:netherite_scrap");
        let err =
            craft_shapeless(ShapelessCraft::NetheriteNugget, &grid).expect_err("scrap must refuse");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 4,
                found: "minecraft:netherite_scrap",
            }
        );

        // One ingot plus any second item refuses naming the extra cell.
        grid = [None; 9];
        grid[2] = Some(NETHERITE_INGOT);
        grid[7] = Some(NETHERITE_INGOT);
        let err = craft_shapeless(ShapelessCraft::NetheriteNugget, &grid)
            .expect_err("a second item must refuse");
        assert_eq!(
            err,
            CraftError::UnexpectedItem {
                slot: 7,
                found: NETHERITE_INGOT,
            }
        );

        // An empty grid has nothing to break.
        let empty: [Option<&'static str>; 9] = [None; 9];
        let err = craft_shapeless(ShapelessCraft::NetheriteNugget, &empty)
            .expect_err("empty grid must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 0 });
    }

    #[test]
    fn a_copper_door_and_a_redstone_torch_lock_into_one_door_in_any_two_cells() {
        for (door_cell, torch_cell) in [(0usize, 4usize), (4, 0), (2, 6), (8, 1)] {
            let mut grid: [Option<&'static str>; 9] = [None; 9];
            grid[door_cell] = Some("minecraft:copper_door");
            grid[torch_cell] = Some("minecraft:redstone_torch");
            let got = lock_door(DoorLock::Copper, &grid).expect("door + torch must lock");
            assert_eq!(
                got.output, "createdeco:locked_copper_door",
                "{door_cell}/{torch_cell}"
            );
            assert_eq!(got.count, 1, "{door_cell}/{torch_cell}");
            assert_eq!(got.consumed, 2, "{door_cell}/{torch_cell}");
        }
        assert_eq!(DoorLock::ALL, [DoorLock::Copper]);
        assert_eq!(DoorLock::Copper.door(), "minecraft:copper_door");
        assert_eq!(DoorLock::Copper.torch(), "minecraft:redstone_torch");
        assert_eq!(DoorLock::Copper.recipe(), "locked_copper_door");
    }

    #[test]
    fn the_locked_door_recipe_refuses_lone_extras_duplicates_and_an_empty_grid() {
        // A copper door alone misses the torch.
        let mut grid: [Option<&'static str>; 9] = [None; 9];
        grid[4] = Some("minecraft:copper_door");
        let err = lock_door(DoorLock::Copper, &grid).expect_err("door alone must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 0 });

        // A redstone torch alone misses the door.
        grid = [None; 9];
        grid[3] = Some("minecraft:redstone_torch");
        let err = lock_door(DoorLock::Copper, &grid).expect_err("torch alone must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 0 });

        // An item that is neither refuses by name at its own cell.
        grid = [None; 9];
        grid[0] = Some("minecraft:copper_door");
        grid[4] = Some("minecraft:redstone_torch");
        grid[7] = Some("minecraft:iron_door");
        let err = lock_door(DoorLock::Copper, &grid).expect_err("iron door must refuse");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 7,
                found: "minecraft:iron_door",
            }
        );

        // A second copper door is one too many.
        grid = [None; 9];
        grid[0] = Some("minecraft:copper_door");
        grid[4] = Some("minecraft:redstone_torch");
        grid[8] = Some("minecraft:copper_door");
        let err = lock_door(DoorLock::Copper, &grid).expect_err("two doors must refuse");
        assert_eq!(
            err,
            CraftError::UnexpectedItem {
                slot: 8,
                found: "minecraft:copper_door",
            }
        );

        // An empty grid has nothing to lock.
        let empty: [Option<&'static str>; 9] = [None; 9];
        let err = lock_door(DoorLock::Copper, &empty).expect_err("empty grid must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 0 });
    }

    #[test]
    fn nine_nuggets_pack_into_one_netherite_ingot() {
        let mut grid: [Option<&'static str>; 9] = [Some(NETHERITE_NUGGET); 9];
        let got = craft_nuggets(NuggetCraft::Ingot, &grid).expect("the full grid must pack");
        assert_eq!(got.output, "minecraft:netherite_ingot");
        assert_eq!(got.count, 1);
        assert_eq!(got.consumed, 9);
        assert_eq!(NuggetCraft::ALL, [NuggetCraft::Ingot]);
        assert_eq!(NuggetCraft::Ingot.recipe(), "netherite_ingot");

        // Eight nuggets plus one scrap: no ingot, and the scrap cell is named.
        grid[8] = Some("minecraft:netherite_scrap");
        let err = craft_nuggets(NuggetCraft::Ingot, &grid).expect_err("scrap must refuse");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 8,
                found: "minecraft:netherite_scrap",
            }
        );

        // A hole names its missing cell.
        grid[8] = None;
        let err = craft_nuggets(NuggetCraft::Ingot, &grid).expect_err("eight nuggets must miss");
        assert_eq!(err, CraftError::MissingIngredient { slot: 8 });

        // An empty grid misses the first pattern cell.
        let empty: [Option<&'static str>; 9] = [None; 9];
        let err = craft_nuggets(NuggetCraft::Ingot, &empty).expect_err("empty grid must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 0 });
    }

    #[test]
    fn iron_sheet_metal_stays_blocked_on_the_create_reborn_plate_surface() {
        assert_eq!(
            parent_bound_surface("iron_sheet_metal"),
            Some("create_reborn:iron_sheet")
        );
        let empty: [Option<&'static str>; 9] = [None; 9];
        let err = craft_by_id("iron_sheet_metal", &empty).expect_err("parent-bound must refuse");
        assert_eq!(
            err,
            CraftError::ParentBound {
                recipe: "iron_sheet_metal",
                surface: "create_reborn:iron_sheet",
            }
        );
    }

    #[test]
    fn every_full_brick_block_crafts_its_three_shapes_with_the_jar_counts() {
        let want = [
            (Shape::Slab, 6, 3),
            (Shape::Stairs, 4, 6),
            (Shape::Wall, 6, 6),
        ];
        for variant in RedBrick::ALL {
            for (shape, count, consumed) in want {
                let grid = shape_grid(shape.craft_pattern(), variant.output());
                let got =
                    craft_brick_block(variant, shape, &grid).expect("exact jar pattern must craft");
                assert_eq!(got.output, BrickShape::new(variant, shape).output());
                assert_eq!(got.count, count, "{variant:?}/{shape:?}");
                assert_eq!(got.consumed, consumed, "{variant:?}/{shape:?}");
            }
        }
        // Shaped matching ignores the pattern's offset: a slab in the bottom
        // row (the brief's in-game grid) is the same recipe as the top row.
        let mut bottom: [Option<&'static str>; 9] = [None; 9];
        for slot in [6usize, 7, 8] {
            bottom[slot] = Some("createdeco:corner_red_bricks");
        }
        let got = craft_brick_block(RedBrick::Corner, Shape::Slab, &bottom)
            .expect("bottom-row slab must craft");
        assert_eq!(got.output, "createdeco:corner_red_brick_slab");
        assert_eq!(got.count, 6);
        assert_eq!(got.consumed, 3);
    }

    #[test]
    fn full_brick_shaped_recipes_refuse_other_items_and_unshaped_grids() {
        // Vanilla bricks in the same grid: the pattern is right, the item is not.
        let grid = shape_grid(Shape::Slab.craft_pattern(), "minecraft:bricks");
        let err = craft_brick_block(RedBrick::Corner, Shape::Slab, &grid)
            .expect_err("vanilla bricks must refuse");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 0,
                found: "minecraft:bricks",
            }
        );

        // One extra brick outside the wall pattern is an unexpected item.
        let mut grid = shape_grid(Shape::Wall.craft_pattern(), "createdeco:long_red_bricks");
        grid[6] = Some("createdeco:long_red_bricks");
        let err = craft_brick_block(RedBrick::Long, Shape::Wall, &grid)
            .expect_err("extra brick must refuse");
        assert!(
            matches!(err, CraftError::UnexpectedItem { slot: 6, .. }),
            "expected UnexpectedItem at slot 6, got {err:?}"
        );

        // A hole in the stairs pattern names the missing cell.
        let mut grid = shape_grid(Shape::Stairs.craft_pattern(), "createdeco:tiled_red_bricks");
        grid[4] = None;
        let err =
            craft_brick_block(RedBrick::Tiled, Shape::Stairs, &grid).expect_err("hole must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 4 });

        // An empty grid misses the first pattern cell.
        let empty: [Option<&'static str>; 9] = [None; 9];
        let err = craft_brick_block(RedBrick::Short, Shape::Slab, &empty)
            .expect_err("empty grid must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 0 });
    }

    fn coin_grid(item: &'static str, cells: &[usize]) -> [Option<&'static str>; 9] {
        let mut grid: [Option<&'static str>; 9] = [None; 9];
        for &slot in cells {
            grid[slot] = Some(item);
        }
        grid
    }

    #[test]
    fn four_coins_press_into_one_coinstack_and_one_stack_unpacks_into_four() {
        for metal in CoinMetal::ALL {
            let grid = coin_grid(metal.coin(), &[0, 2, 4, 8]);
            let got = craft_coinstack(metal, &grid).expect("four coins must press");
            assert_eq!(got.output, metal.coinstack(), "{metal:?}");
            assert_eq!(got.count, 1, "{metal:?}");
            assert_eq!(got.consumed, 4, "{metal:?}");

            let grid = coin_grid(metal.coinstack(), &[4]);
            let got = unstack_coins(metal, &grid).expect("one stack must unpack");
            assert_eq!(got.output, metal.coin(), "{metal:?}");
            assert_eq!(got.count, 4, "{metal:?}");
            assert_eq!(got.consumed, 1, "{metal:?}");
        }
        assert_eq!(CoinMetal::ALL.len(), 7);
        assert_eq!(CoinMetal::Netherite.stem(), "netherite");
        assert_eq!(CoinMetal::Netherite.coin(), "createdeco:netherite_coin");
        assert_eq!(
            CoinMetal::Netherite.coinstack(),
            "createdeco:netherite_coinstack"
        );
    }

    #[test]
    fn the_coin_recipes_refuse_mixed_metals_extra_items_and_an_empty_grid() {
        // Four coins of another metal: the first cell names the wrong item.
        let grid = coin_grid(CoinMetal::Copper.coin(), &[0, 2, 4, 8]);
        let err =
            craft_coinstack(CoinMetal::Netherite, &grid).expect_err("mixed metal must refuse");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 0,
                found: CoinMetal::Copper.coin(),
            }
        );

        // Three coins: the fourth cell is named as missing.
        let grid = coin_grid(CoinMetal::Gold.coin(), &[0, 2, 4]);
        let err = craft_coinstack(CoinMetal::Gold, &grid).expect_err("three coins must miss");
        assert!(
            matches!(err, CraftError::MissingIngredient { .. }),
            "{err:?}"
        );

        // Five coins: the fifth is unexpected.
        let grid = coin_grid(CoinMetal::Gold.coin(), &[0, 1, 2, 3, 4]);
        let err = craft_coinstack(CoinMetal::Gold, &grid).expect_err("five coins must refuse");
        assert_eq!(
            err,
            CraftError::UnexpectedItem {
                slot: 4,
                found: CoinMetal::Gold.coin(),
            }
        );

        // A coin alone is no coinstack.
        let grid = coin_grid(CoinMetal::Gold.coin(), &[4]);
        let err = unstack_coins(CoinMetal::Gold, &grid).expect_err("a coin is not a stack");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 4,
                found: CoinMetal::Gold.coin(),
            }
        );

        // An empty grid has nothing to press.
        let empty: [Option<&'static str>; 9] = [None; 9];
        let err = craft_coinstack(CoinMetal::Netherite, &empty).expect_err("empty must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 0 });
    }

    #[test]
    fn a_broken_coinstack_drops_four_coins_per_layer_up_to_eight() {
        for metal in CoinMetal::ALL {
            for layers in 1..=MAX_COINSTACK_LAYERS {
                let loot = coinstack_loot(metal, layers).expect("1..=8 layers must drop");
                assert_eq!(loot.coin, metal.coin(), "{metal:?}/{layers}");
                assert_eq!(
                    loot.count,
                    u32::from(layers) * COINS_PER_LAYER,
                    "{metal:?}/{layers}"
                );
            }
            assert_eq!(coinstack_loot(metal, 0), None);
            assert_eq!(coinstack_loot(metal, MAX_COINSTACK_LAYERS + 1), None);
        }
        assert_eq!(COINS_PER_LAYER, 4);
        assert_eq!(MAX_COINSTACK_LAYERS, 8);
    }

    #[test]
    fn the_four_remaining_coin_piles_round_trip_and_stay_off_the_parent_press() {
        let want = [
            (CoinMetal::Copper, "copper"),
            (CoinMetal::Gold, "gold"),
            (CoinMetal::Netherite, "netherite"),
            (CoinMetal::Iron, "iron"),
            (CoinMetal::Zinc, "zinc"),
            (CoinMetal::Brass, "brass"),
            (CoinMetal::IndustrialIron, "industrial_iron"),
        ];
        assert_eq!(CoinMetal::ALL.len(), want.len());
        assert_eq!(COIN_PRESS_SURFACE, "create_reborn:mechanical_press");
        for (metal, stem) in want {
            assert_eq!(metal.stem(), stem);
            assert_eq!(metal.coin(), format!("createdeco:{stem}_coin"));
            assert_eq!(metal.coinstack(), format!("createdeco:{stem}_coinstack"));
            let grid = coin_grid(metal.coin(), &[0, 2, 4, 8]);
            let got = craft_coinstack(metal, &grid).expect("four coins must press");
            assert_eq!(got.output, metal.coinstack(), "{stem}");
            assert_eq!(got.count, 1, "{stem}");
            assert_eq!(got.consumed, 4, "{stem}");
            let grid = coin_grid(metal.coinstack(), &[4]);
            let got = unstack_coins(metal, &grid).expect("one stack must unpack");
            assert_eq!(got.output, metal.coin(), "{stem}");
            assert_eq!(got.count, 4, "{stem}");
            assert_eq!(got.consumed, 1, "{stem}");
        }
    }

    fn window_grid(ingot: &'static str, centre: Option<&'static str>) -> [Option<&'static str>; 9] {
        let mut grid: [Option<&'static str>; 9] = [None; 9];
        for slot in WINDOW_INGOT_CELLS {
            grid[slot] = Some(ingot);
        }
        grid[WINDOW_GLASS_CELL] = centre;
        grid
    }

    #[test]
    fn three_ingots_around_one_glass_craft_two_windows() {
        for metal in WindowMetal::ALL {
            let got = craft_window(metal, &window_grid(metal.ingot(), Some(WINDOW_GLASS)))
                .expect("exact jar grid must craft");
            assert_eq!(got.output, metal.output(), "{metal:?}");
            assert_eq!(got.count, WINDOW_COUNT, "{metal:?}");
            assert_eq!(got.consumed, WINDOW_CONSUMED, "{metal:?}");
            assert_eq!(
                metal.recipe(),
                format!("{}_window", metal.stem()),
                "{metal:?}"
            );
        }
        assert_eq!(WindowMetal::Iron.output(), "createdeco:iron_window");
        assert_eq!(WindowMetal::Copper.output(), "createdeco:copper_window");
    }

    #[test]
    fn the_window_recipe_refuses_wrong_missing_and_extra_items() {
        // The other metal is not this window's ingot.
        let grid = window_grid("minecraft:copper_ingot", Some(WINDOW_GLASS));
        let err = craft_window(WindowMetal::Iron, &grid).expect_err("wrong ingot must refuse");
        assert!(
            matches!(err, CraftError::WrongIngredient { slot: 1, .. }),
            "expected WrongIngredient at slot 1, got {err:?}"
        );
        // No glass in the centre.
        let grid = window_grid("minecraft:iron_ingot", None);
        let err = craft_window(WindowMetal::Iron, &grid).expect_err("missing glass must refuse");
        assert!(
            matches!(err, CraftError::MissingIngredient { slot: 4 }),
            "expected MissingIngredient at slot 4, got {err:?}"
        );
        // A brick is not a colorless glass tag member.
        let grid = window_grid("minecraft:iron_ingot", Some("minecraft:bricks"));
        let err = craft_window(WindowMetal::Iron, &grid).expect_err("brick centre must refuse");
        assert!(
            matches!(err, CraftError::WrongIngredient { slot: 4, .. }),
            "expected WrongIngredient at slot 4, got {err:?}"
        );
        // A fifth ingot outside the pattern is unexpected.
        let mut grid = window_grid("minecraft:iron_ingot", Some(WINDOW_GLASS));
        grid[0] = Some("minecraft:iron_ingot");
        let err = craft_window(WindowMetal::Iron, &grid).expect_err("corner must refuse");
        assert!(
            matches!(err, CraftError::UnexpectedItem { slot: 0, .. }),
            "expected UnexpectedItem at slot 0, got {err:?}"
        );
        // The empty grid misses the first ingot.
        let empty: [Option<&'static str>; 9] = [None; 9];
        let err = craft_window(WindowMetal::Copper, &empty).expect_err("empty must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 1 });
    }

    #[test]
    fn the_window_tag_files_declare_the_rule_ingredients() {
        // The jar recipes name c: tags and this pin has no engine-level common
        // tags, so the port declares them; these are the only values shipped.
        fn compact(text: &str) -> String {
            text.split_whitespace().collect()
        }
        for metal in WindowMetal::ALL {
            let tag = match metal {
                WindowMetal::Iron => include_str!("../data/c/tags/item/ingots/iron.json"),
                WindowMetal::Copper => include_str!("../data/c/tags/item/ingots/copper.json"),
            };
            assert_eq!(
                compact(tag),
                format!("{{\"values\":[\"{}\"]}}", metal.ingot()),
                "{metal:?}"
            );
        }
        let glass = include_str!("../data/c/tags/item/glass_blocks/colorless.json");
        assert_eq!(
            compact(glass),
            format!("{{\"values\":[\"{WINDOW_GLASS}\"]}}")
        );
    }

    fn pane_grid(window: &'static str) -> [Option<&'static str>; 9] {
        let mut grid: [Option<&'static str>; 9] = [None; 9];
        for slot in WINDOW_PANE_CELLS {
            grid[slot] = Some(window);
        }
        grid
    }

    #[test]
    fn six_windows_in_two_rows_craft_sixteen_panes() {
        for metal in WindowMetal::ALL {
            let grid = pane_grid(metal.output());
            let got = craft_window_pane(metal, &grid).expect("the jar's two rows must craft");
            assert_eq!(got.output, metal.pane(), "{metal:?}");
            assert_eq!(got.count, WINDOW_PANE_COUNT, "{metal:?}");
            assert_eq!(got.consumed, WINDOW_PANE_CONSUMED, "{metal:?}");
            assert_eq!(metal.pane_recipe(), format!("{}_window_pane", metal.stem()));
        }
        assert_eq!(WINDOW_PANE_CELLS, [0, 1, 2, 3, 4, 5]);
        assert_eq!(WINDOW_PANE_COUNT, 16);
        assert_eq!(WINDOW_PANE_CONSUMED, 6);
        assert_eq!(WindowMetal::Iron.pane(), "createdeco:iron_window_pane");
        assert_eq!(WindowMetal::Copper.pane(), "createdeco:copper_window_pane");
    }

    #[test]
    fn a_pane_connects_on_exactly_its_pane_sides() {
        use PaneSide::{East, North, South, West};

        // Every one of the 16 connection states: an arrangement with panes on a
        // subset of the four sides reports exactly that subset.
        for mask in 0u8..16 {
            let sides: Vec<PaneSide> = PaneSide::ALL
                .into_iter()
                .enumerate()
                .filter(|(bit, _)| mask & (1 << bit) != 0)
                .map(|(_, side)| side)
                .collect();
            let neighbours: Vec<(PaneSide, PaneNeighbour)> = sides
                .iter()
                .map(|&side| (side, PaneNeighbour::Pane))
                .collect();
            let got = PaneConnections::from_neighbours(&neighbours);
            for side in PaneSide::ALL {
                assert_eq!(
                    got.connects(side),
                    sides.contains(&side),
                    "mask {mask:04b}, side {}",
                    side.name()
                );
            }
        }

        // The exact state strings this slice brief names: a straight run
        // (east and west) and the north-south pair.
        let run = PaneConnections::from_neighbours(&[
            (West, PaneNeighbour::Pane),
            (East, PaneNeighbour::Pane),
        ]);
        assert_eq!(
            run.state(),
            "[east=true,north=false,south=false,waterlogged=false,west=true]"
        );
        let corner = PaneConnections::from_neighbours(&[
            (North, PaneNeighbour::Pane),
            (South, PaneNeighbour::Pane),
        ]);
        assert_eq!(
            corner.state(),
            "[east=false,north=true,south=true,waterlogged=false,west=false]"
        );

        // A lone pane stays all-false (slice 17's in-game readback).
        let lone = PaneConnections::default();
        assert_eq!(
            lone.state(),
            "[east=false,north=false,south=false,waterlogged=false,west=false]"
        );

        // A sturdy face attaches like a pane; a non-solid shape never attaches.
        assert_eq!(
            PaneConnections::from_neighbours(&[(East, PaneNeighbour::Sturdy)]),
            PaneConnections::from_neighbours(&[(East, PaneNeighbour::Pane)])
        );
        assert_eq!(
            PaneConnections::from_neighbours(&[(East, PaneNeighbour::Other)]),
            PaneConnections::default()
        );

        // A side named twice is still one connection.
        assert_eq!(
            PaneConnections::from_neighbours(&[
                (East, PaneNeighbour::Pane),
                (East, PaneNeighbour::Pane),
            ]),
            PaneConnections::from_neighbours(&[(East, PaneNeighbour::Pane)])
        );
    }

    #[test]
    fn every_vanilla_input_leftover_cuts_from_its_ingot_with_the_jar_count() {
        let want = [
            (MetalLeftover::CopperBars, 4),
            (MetalLeftover::CopperBarsOverlay, 4),
            (MetalLeftover::CopperCatwalk, 4),
            (MetalLeftover::CopperCatwalkRailing, 8),
            (MetalLeftover::CopperCatwalkStairs, 2),
            (MetalLeftover::CopperMeshFence, 4),
            (MetalLeftover::CopperSupportWedge, 4),
            (MetalLeftover::IronBarsOverlay, 4),
            (MetalLeftover::IronCatwalk, 4),
            (MetalLeftover::IronCatwalkRailing, 8),
            (MetalLeftover::IronCatwalkStairs, 2),
            (MetalLeftover::IronLadder, 2),
            (MetalLeftover::IronMeshFence, 4),
            (MetalLeftover::IronSupportWedge, 4),
        ];
        assert_eq!(MetalLeftover::ALL.len(), want.len());
        for (leftover, count) in want {
            let got = cut_leftover(leftover.ingot(), leftover).expect("the jar ingot must cut");
            assert_eq!(got.output, leftover.output(), "{leftover:?}");
            assert_eq!(got.count, count, "{leftover:?}");
            assert_eq!(got.consumed, 1, "{leftover:?}");
            assert_eq!(
                leftover.recipe(),
                format!("{}_from_stonecutting", leftover.stem()),
                "{leftover:?}"
            );
        }
        let err = cut_leftover("minecraft:stone", MetalLeftover::IronCatwalk)
            .expect_err("stone is not a carried leftover input");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 600,
                found: "minecraft:stone",
            }
        );
    }

    #[test]
    fn mossy_red_bricks_craft_from_bricks_and_either_moss_source() {
        for craft in MossyCraft::ALL {
            let mut grid: [Option<&'static str>; 9] = [None; 9];
            grid[0] = Some(MOSSY_BASE);
            grid[7] = Some(craft.ingredient());
            let got = craft_mossy(craft, &grid).expect("bricks + moss must craft");
            assert_eq!(got.output, MOSSY_OUTPUT, "{craft:?}");
            assert_eq!(got.count, 1, "{craft:?}");
            assert_eq!(got.consumed, 2, "{craft:?}");
            assert_eq!(
                craft.recipe(),
                format!("mossy_red_bricks_from_{}", craft.stem()),
                "{craft:?}"
            );
        }
        // Bricks alone miss the moss.
        let mut grid: [Option<&'static str>; 9] = [None; 9];
        grid[4] = Some(MOSSY_BASE);
        let err = craft_mossy(MossyCraft::Vine, &grid).expect_err("bricks alone must miss");
        assert_eq!(err, CraftError::MissingIngredient { slot: 0 });
        // A second bricks block is not the moss: named at its own cell.
        grid[6] = Some(MOSSY_BASE);
        let err = craft_mossy(MossyCraft::Vine, &grid).expect_err("two bricks must refuse");
        assert_eq!(
            err,
            CraftError::UnexpectedItem {
                slot: 6,
                found: MOSSY_BASE,
            }
        );
        // A stranger item refuses at its own cell.
        grid[6] = Some("minecraft:dirt");
        let err = craft_mossy(MossyCraft::Vine, &grid).expect_err("dirt must refuse");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 6,
                found: "minecraft:dirt",
            }
        );
    }

    #[test]
    fn mossy_brick_shapes_cut_and_craft_from_the_carried_mossy_block() {
        for shape in Shape::ALL {
            let cut = cut_mossy(MOSSY_OUTPUT, shape).expect("the carried mossy block must cut");
            assert_eq!(cut.output, shape.mossy_output(), "{shape:?}");
            assert_eq!(cut.count, shape.count(), "{shape:?}");
            assert_eq!(cut.consumed, 1, "{shape:?}");
            assert_eq!(
                mossy_recipe_id(shape),
                format!("{}_from_mossy_red_bricks_stonecutting", shape.mossy_stem()),
                "{shape:?}"
            );
            let mut grid: [Option<&'static str>; 9] = [None; 9];
            for (slot, on) in shape.craft_pattern().iter().enumerate() {
                if *on {
                    grid[slot] = Some(MOSSY_OUTPUT);
                }
            }
            let got = craft_mossy_block(shape, &grid).expect("the jar pattern must craft");
            assert_eq!(got.output, shape.mossy_output(), "{shape:?}");
            assert_eq!(got.count, shape.craft_count(), "{shape:?}");
            assert_eq!(got.consumed, shape.craft_consumed(), "{shape:?}");
        }
        // Stone is not a carried mossy input: the stonecutter's slot is named.
        let err = cut_mossy("minecraft:stone", Shape::Slab).expect_err("stone must refuse");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 600,
                found: "minecraft:stone",
            }
        );
        // Vanilla bricks never craft a mossy shape: the first pattern cell names it.
        let mut grid: [Option<&'static str>; 9] = [None; 9];
        grid[0] = Some("minecraft:bricks");
        let err = craft_mossy_block(Shape::Slab, &grid).expect_err("vanilla bricks must refuse");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 0,
                found: "minecraft:bricks",
            }
        );
    }

    #[test]
    fn catwalk_stairs_craft_from_their_catwalk_and_bars_corner() {
        for kind in CatwalkStairs::ALL {
            let mut grid: [Option<&'static str>; 9] = [None; 9];
            grid[1] = Some(kind.catwalk());
            grid[3] = Some(kind.catwalk());
            grid[4] = Some(kind.bars());
            let want = CraftOutcome {
                output: kind.output(),
                count: 2,
                consumed: 3,
            };
            assert_eq!(craft_catwalk_stairs(kind, &grid), Ok(want), "{kind:?}");
            // Shaped matching is offset-independent: the same corner one
            // row and one column further in.
            let mut shifted: [Option<&'static str>; 9] = [None; 9];
            shifted[5] = Some(kind.catwalk());
            shifted[7] = Some(kind.catwalk());
            shifted[8] = Some(kind.bars());
            assert_eq!(craft_catwalk_stairs(kind, &shifted), Ok(want), "{kind:?}");
            // The other bars item is not this recipe's ingredient.
            let other = match kind {
                CatwalkStairs::Iron => "createdeco:copper_bars",
                CatwalkStairs::Copper => "minecraft:iron_bars",
            };
            let mut wrong: [Option<&'static str>; 9] = [None; 9];
            wrong[1] = Some(kind.catwalk());
            wrong[3] = Some(kind.catwalk());
            wrong[4] = Some(other);
            assert_eq!(
                craft_catwalk_stairs(kind, &wrong),
                Err(CraftError::WrongIngredient {
                    slot: 4,
                    found: other,
                }),
                "{kind:?}"
            );
            // Catwalks alone miss the bars cell.
            let mut alone: [Option<&'static str>; 9] = [None; 9];
            alone[1] = Some(kind.catwalk());
            alone[3] = Some(kind.catwalk());
            assert_eq!(
                craft_catwalk_stairs(kind, &alone),
                Err(CraftError::MissingIngredient { slot: 4 }),
                "{kind:?}"
            );
            // An item in the pattern's empty corner is unexpected.
            let mut extra: [Option<&'static str>; 9] = [None; 9];
            extra[0] = Some("minecraft:bricks");
            extra[1] = Some(kind.catwalk());
            extra[3] = Some(kind.catwalk());
            extra[4] = Some(kind.bars());
            assert_eq!(
                craft_catwalk_stairs(kind, &extra),
                Err(CraftError::UnexpectedItem {
                    slot: 0,
                    found: "minecraft:bricks",
                }),
                "{kind:?}"
            );
        }
        let empty: [Option<&'static str>; 9] = [None; 9];
        assert_eq!(
            craft_catwalk_stairs(CatwalkStairs::Iron, &empty),
            Err(CraftError::MissingIngredient { slot: 1 })
        );
        // The jar's two recipes do not share one bars item.
        assert_ne!(CatwalkStairs::Iron.bars(), CatwalkStairs::Copper.bars());
    }

    #[test]
    fn the_pane_recipe_refuses_one_row_transposed_wrong_and_extra_items() {
        // One row of three is not the two-row pattern: the second row misses.
        let mut grid: [Option<&'static str>; 9] = [None; 9];
        for slot in [0usize, 1, 2] {
            grid[slot] = Some(WindowMetal::Iron.output());
        }
        let err = craft_window_pane(WindowMetal::Iron, &grid).expect_err("one row must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 3 });
        // The pattern is not rotatable: a 3x2 grid leaves the third pattern
        // column empty (the matcher is anchored on the occupied bounding box).
        let mut grid: [Option<&'static str>; 9] = [None; 9];
        for slot in [0usize, 1, 3, 4, 6, 7] {
            grid[slot] = Some(WindowMetal::Iron.output());
        }
        let err = craft_window_pane(WindowMetal::Iron, &grid).expect_err("transposed must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 2 });
        // The other metal's window is not this pane's ingredient.
        let grid = pane_grid(WindowMetal::Copper.output());
        let err = craft_window_pane(WindowMetal::Iron, &grid).expect_err("wrong window");
        assert!(
            matches!(err, CraftError::WrongIngredient { slot: 0, .. }),
            "expected WrongIngredient at slot 0, got {err:?}"
        );
        // A brick inside the pattern names its cell.
        let mut grid = pane_grid(WindowMetal::Copper.output());
        grid[4] = Some("minecraft:bricks");
        let err = craft_window_pane(WindowMetal::Copper, &grid).expect_err("brick must refuse");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 4,
                found: "minecraft:bricks",
            }
        );
        // An empty grid misses the first cell.
        let empty: [Option<&'static str>; 9] = [None; 9];
        let err = craft_window_pane(WindowMetal::Copper, &empty).expect_err("empty must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 0 });
    }

    #[test]
    fn every_storage_block_cuts_one_hull_and_other_metals_refuse() {
        assert_eq!(HullMetal::ALL, [HullMetal::Iron, HullMetal::Copper]);
        for metal in HullMetal::ALL {
            let got = cut_hull(metal.storage_block(), metal);
            let got = got.expect("the storage block must cut");
            assert_eq!(got.output, metal.output(), "{metal:?}");
            assert_eq!(got.count, 1, "{metal:?}");
            assert_eq!(got.consumed, 1, "{metal:?}");
            let stem = match metal {
                HullMetal::Iron => "iron",
                HullMetal::Copper => "copper",
            };
            assert_eq!(metal.stem(), stem);
            assert_eq!(metal.storage_tag(), format!("c:storage_blocks/{stem}"));
            assert_eq!(metal.recipe(), format!("{stem}_hull_from_stonecutting"));
            // The shaped twin is still parent-bound: no c:plates provider exists.
            assert_eq!(metal.shaped_surface(), format!("c:plates/{stem}"));
            let err = cut_hull("minecraft:stone", metal);
            let err = err.expect_err("stone is not a hull input");
            assert_eq!(
                err,
                CraftError::WrongIngredient {
                    slot: 600,
                    found: "minecraft:stone",
                }
            );
        }
        assert_eq!(HullMetal::Iron.output(), "createdeco:iron_hull");
        assert_eq!(HullMetal::Copper.output(), "createdeco:copper_hull");
        assert_eq!(HullMetal::Iron.storage_block(), "minecraft:iron_block");
        assert_eq!(HullMetal::Copper.storage_block(), "minecraft:copper_block");
        let err = cut_hull("minecraft:copper_block", HullMetal::Iron);
        let err = err.expect_err("the other metal's storage block must refuse");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 600,
                found: "minecraft:copper_block",
            }
        );
    }

    #[test]
    fn the_hull_tag_files_declare_the_storage_blocks() {
        // The jar stonecutting recipes name c:storage_blocks tags and this pin
        // has no engine-level common tags, so the port declares them; these
        // are the only values shipped.
        fn compact(text: &str) -> String {
            text.split_whitespace().collect()
        }
        for metal in HullMetal::ALL {
            let tag = match metal {
                HullMetal::Iron => include_str!("../data/c/tags/item/storage_blocks/iron.json"),
                HullMetal::Copper => include_str!("../data/c/tags/item/storage_blocks/copper.json"),
            };
            let want = format!("{{\"values\":[\"{}\"]}}", metal.storage_block());
            assert_eq!(compact(tag), want, "{metal:?}");
        }
    }
}
